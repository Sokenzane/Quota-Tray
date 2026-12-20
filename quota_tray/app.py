"""Tray application: icon, tooltip, menu, sounds, notifications and the reset flash."""
from __future__ import annotations

import os
import threading
import time
from typing import Callable, List, Optional, Sequence, Tuple

from . import autostart, dialogs, i18n, paths, sounds, statusline_setup
from .active import foreground_provider
from .codex_reader import forget_listing
from .gemini_reader import stop_running
from .config import LOW_ALERT_CHOICES, ROTATE_CHOICES, Config
from .detail_ui import DetailUI
from .formatting import fmt_clock, tooltip, window_short
from .frames import build_frames, pick_frame
from .i18n import t
from .demo import DemoState, demo_history
from .history import History
from .icon import BADGE, BARS, IconItem, render_icon, set_thresholds
from .model import ProviderData, Snapshot
from .monitor import Event, Monitor
from .providers import PROVIDERS, by_key, color_of, move_first, real_readers

POLL_SECONDS = 20
FLASH_SECONDS = 10
TICK_SECONDS = 0.5  # how often the icon is checked for changes, flashes and rotations
ACTIVE_CHECK_SECONDS = 2  # how often the foreground tool is looked at
ACTIVE_HOLD_SECONDS = 15  # keep showing that provider this long after its tool lost the focus
HISTORY_HOURS = 24  # span of the chart in the details window


def tray_icon_size() -> int:
    """Size in pixels Windows uses for tray icons (16 at 100 % scaling)."""
    try:
        import ctypes

        return int(ctypes.windll.user32.GetSystemMetrics(49)) or 16  # type: ignore[attr-defined]  # SM_CXSMICON
    except (AttributeError, OSError):
        return 16


def icon_item(data: ProviderData, now: float) -> IconItem:
    five = data.five_hour.remaining(now) if data.five_hour else None
    seven = data.seven_day.remaining(now) if data.seven_day else None
    return IconItem(data.key, color_of(data.key), data.icon_remaining(now), five, seven)


class TrayApp:
    def __init__(self, demo: bool = False) -> None:
        self.cfg = Config.load()
        set_thresholds(self.cfg.warn_threshold, self.cfg.critical_threshold)
        self.demo = DemoState() if demo else None
        self.demo_series = demo_history(time.time()) if demo else {}
        self.monitor = Monitor(self.demo.readers() if self.demo else real_readers(), self.cfg.low_alert)
        self.history = History()
        if self.cfg.history and self.demo is None:
            self.history.load()
        self.active_key: Optional[str] = None  # provider whose tool is in the foreground
        self.active_until = 0.0
        self.snapshot = Snapshot(tuple(ProviderData(p.name, available=False) for p in PROVIDERS))
        self.size = tray_icon_size()
        self.flash_until = 0.0
        self.flash_key: Optional[str] = None  # provider whose reset is flashing
        self.icon = None
        self.extra_icons: list = []  # with "one icon per service": the icons after the first one
        self._extra_lock = threading.Lock()
        self._loop_thread: Optional[threading.Thread] = None
        self._menu_dirty = threading.Event()
        self.ui = DetailUI(self.visible, self.history_series)
        self._stop = threading.Event()
        self._refresh_now = threading.Event()
        self._last_key: Optional[tuple] = None
        self._next_poll_at: Optional[float] = None  # exact time of the next known reset
        self._error_noted = False

    # ----- what is shown -----

    def visible(self) -> List[ProviderData]:
        """Providers to show, in the user's order: turned on and present on this PC."""
        shown = []
        for key in self.cfg.ordered():
            data = self.snapshot.get(key)
            if data is not None and data.available and self.cfg.is_shown(key):
                shown.append(data)
        return shown

    def history_series(self, key: str) -> List[Tuple[float, float]]:
        """Last HISTORY_HOURS of readings for the details window's chart."""
        if not self.cfg.history:
            return []
        since = time.time() - HISTORY_HOURS * 3600
        if self.demo:
            return [point for point in self.demo_series.get(key, []) if point[0] >= since]
        if key == "claude":
            current = self.snapshot.get(key)
            if not current or not current.profile:
                return []  # never plot legacy points of unknown origin
            key = current.series_key
        return self.history.series(key, since)

    def _focus_key(self, now: float) -> Optional[str]:
        """Provider to hold on screen: the one flashing, else the one in the foreground."""
        if now < self.flash_until:
            return self.flash_key
        if self.cfg.follow_active and now < self.active_until:
            return self.active_key
        return None

    def _frame(self, now: float) -> Tuple[List[ProviderData], bool]:
        """Providers of the frame to draw now, and whether it flashes."""
        providers = self.visible()
        frames = build_frames(providers, self.cfg.icon_style)
        flashing = now < self.flash_until
        focus_key = self._focus_key(now)
        focus = next((i for i, p in enumerate(providers) if p.key == focus_key), None)
        index = pick_frame(frames, now, self.cfg.rotate_seconds, focus)
        frame = frames[index] if index < len(frames) else []
        highlight = flashing and int(now * 2) % 2 == 0 and any(p.key == self.flash_key for p in frame)
        return frame, highlight

    def _style(self) -> str:
        return self.cfg.icon_style

    def _slots(self, now: float) -> List[Tuple[List[ProviderData], bool]]:
        """What each tray icon shows: one rotating icon, or one fixed icon per provider."""
        if not self.cfg.separate_icons:
            return [self._frame(now)]
        blink = now < self.flash_until and int(now * 2) % 2 == 0
        slots = [([p], blink and p.key == self.flash_key) for p in self.visible()]
        return slots or [([], False)]

    def _slot_tooltips(self, now: float) -> List[str]:
        if not self.cfg.separate_icons:
            return [tooltip(self.visible(), now)]
        return [tooltip(providers, now) for providers, _ in self._slots(now)]

    def _new_images(self, now: float) -> list:
        """One entry per tray icon: its new image, or None if it would look the same as now."""
        slots = self._slots(now)
        previous = self._last_key if isinstance(self._last_key, list) else []
        drawn = []
        for index, (providers, highlight) in enumerate(slots):
            items = [icon_item(p, now) for p in providers]
            key = (tuple((i.key, _round(i.remaining), _round(i.five_hour), _round(i.seven_day)) for i in items),
                   self._style(), highlight)
            if index < len(previous) and previous[index] == key:
                drawn.append(None)
                continue
            image = render_icon(items, self.size, self._style(), highlight)
            # Remembered only once drawn: a failed drawing is tried again at the next tick.
            previous = previous[:index] + [key] + previous[index + 1:]
            self._last_key = previous
            drawn.append(image)
        self._last_key = previous[:len(slots)]
        return drawn

    def _new_image(self, now: float):
        """The first icon's new image, or None if it would look the same as the current one."""
        return self._new_images(now)[0]

    # ----- menu (pystray calls each action with the icon and the item) -----

    def _menu(self):
        import pystray

        item = pystray.MenuItem

        def choice(label: Callable[[], str], attribute: str, value: object):
            return item(lambda _i: label(), self._set(attribute, value),
                        checked=lambda _i: getattr(self.cfg, attribute) == value, radio=True)

        providers = pystray.Menu(*[
            item(self._provider_label(p.key), self._toggle_provider(p.key),
                 checked=lambda _i, key=p.key: self.cfg.is_shown(key))
            for p in PROVIDERS])
        speeds = pystray.Menu(*[choice(lambda n=n: t("menu.seconds", n=n), "rotate_seconds", n)
                                for n in ROTATE_CHOICES])
        icon_menu = pystray.Menu(
            choice(lambda: t("menu.icon_badge"), "icon_style", BADGE),
            choice(lambda: t("menu.icon_bars"), "icon_style", BARS),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.icon_separate"), self._toggle("separate_icons"),
                 checked=lambda _i: self.cfg.separate_icons),
            item(lambda _i: t("menu.icon_speed"), speeds, enabled=lambda _i: not self.cfg.separate_icons),
        )
        languages = pystray.Menu(
            choice(lambda: t("lang.auto"), "language", "auto"),
            choice(lambda: "English", "language", "en"),
            choice(lambda: "Français", "language", "fr"),
        )
        first = pystray.Menu(*[item(by_key(p.key).name, self._put_first(p.key)) for p in PROVIDERS])
        providers = pystray.Menu(*(list(providers.items) + [pystray.Menu.SEPARATOR,
                                                            item(lambda _i: t("menu.put_first"), first)]))
        low_alert = pystray.Menu(*[choice(lambda n=n: t("menu.below", n=n), "low_alert", n)
                                   for n in LOW_ALERT_CHOICES])
        demo = [item(lambda _i: t("demo.menu"), self._demo_menu()), pystray.Menu.SEPARATOR] if self.demo else []
        return pystray.Menu(
            *demo,
            item(lambda _i: t("menu.details"), lambda _icon, _item: self.ui.toggle(), default=True),
            item(lambda _i: t("menu.refresh"), lambda _icon, _item: self._refresh_now.set()),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.agents"), providers),
            item(lambda _i: t("menu.icon"), icon_menu),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.sound"), self._toggle("sound"), checked=lambda _i: self.cfg.sound),
            item(lambda _i: t("menu.notifications"), self._toggle("notifications"),
                 checked=lambda _i: self.cfg.notifications),
            item(lambda _i: t("menu.low_alert"), low_alert),
            item(lambda _i: t("menu.follow_active"), self._toggle("follow_active"),
                 checked=lambda _i: self.cfg.follow_active),
            item(lambda _i: t("menu.history"), self._toggle_history, checked=lambda _i: self.cfg.history),
            # Changes outside the app's own folder are off in the demo, which must not touch real files.
            item(lambda _i: t("menu.autostart"), self._toggle_autostart,
                 checked=lambda _i: self.demo is None and autostart.is_enabled(), enabled=self.demo is None),
            item(lambda _i: t("menu.connect_claude"), self._connect_claude, enabled=self.demo is None),
            item(lambda _i: t("menu.language"), languages),
            item(lambda _i: t("menu.open_folder"), self._open_folder, enabled=self.demo is None),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.quit"), self._quit),
        )

    # ----- demo menu (--demo only) -----

    def _demo_menu(self):
        import pystray

        item = pystray.MenuItem
        demo = self.demo

        def per_provider(action: Callable[[str], str]):
            return pystray.Menu(*[item(p.name, self._demo_action(action, p.key)) for p in PROVIDERS])

        actives = pystray.Menu(*[item(p.name, self._demo_active(p.key),
                                      checked=lambda _i, key=p.key: self._focus_key(time.time()) == key, radio=True)
                                 for p in PROVIDERS],
                               item(lambda _i: t("demo.none"), self._demo_active(None)))
        return pystray.Menu(
            item(lambda _i: t("demo.reset"), per_provider(demo.reset_soon)),
            item(lambda _i: t("demo.low"), per_provider(demo.low)),
            item(lambda _i: t("demo.running_out"), per_provider(demo.running_out)),
            item(lambda _i: t("demo.full"), per_provider(demo.full)),
            item(lambda _i: t("demo.no_data"), per_provider(demo.toggle_data)),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("demo.active"), actives),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("demo.restart"), self._demo_restart),
        )

    def _demo_action(self, action: Callable[[str], str], key: str) -> Callable[..., None]:
        def run(_icon, _item) -> None:
            action(key)
            self._last_key = None
            self._refresh_now.set()  # the next poll sees the change (and any reset or low quota)
        return run

    def _demo_active(self, key: Optional[str]) -> Callable[..., None]:
        def run(_icon, _item) -> None:
            self.active_key = key
            self.active_until = time.time() + 60 if key else 0.0
            self._last_key = None
        return run

    def _demo_restart(self, _icon, _item) -> None:
        self.demo.reset_all()
        self.demo_series = demo_history(time.time())
        self.flash_until = self.active_until = 0.0
        self._last_key = None
        self._refresh_now.set()

    def _update_menu(self) -> None:
        """Ask each icon's thread to rebuild. A failed request stays pending for the next poll."""
        if self.icon is None:
            return
        self._menu_dirty.clear()
        with self._extra_lock:
            icons = [self.icon] + list(self.extra_icons)
        for icon in icons:
            try:
                icon.update_menu()
            except Exception:
                self._menu_dirty.set()
                self._note_error()

    def _icon_class(self, base):
        """Route both pystray callbacks and poll requests through the Win32 message loop."""
        if os.name != "nt":
            return base
        from pystray._util import win32

        refresh = win32.WM_USER + 42
        app = self

        class TrayIcon(base):
            _popup = False

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._creator = threading.get_ident()
                self._message_handlers[refresh] = lambda _w, _l: self.update_menu()

            def _owner(self) -> int:
                """The thread running this icon's message loop (each extra icon has its own)."""
                thread = getattr(self, "_thread", None)
                return thread.ident if thread is not None and thread.ident else self._creator

            def _on_notify(self, wparam, lparam):
                self._popup = lparam == win32.WM_RBUTTONUP
                try:
                    return super()._on_notify(wparam, lparam)
                finally:
                    self._popup = False
                    if app._menu_dirty.is_set():
                        self.update_menu()

            def update_menu(self):
                if app._stop.is_set():
                    return
                if threading.get_ident() != self._owner():
                    if not win32.PostMessage(self._hwnd, refresh, 0, 0):
                        raise OSError("Could not request a menu refresh")
                    return
                if self._popup:  # TrackPopupMenuEx has its own message pump
                    app._menu_dirty.set()
                    return
                app._menu_dirty.clear()
                try:
                    super().update_menu()
                except Exception:
                    app._menu_dirty.set()
                    app._note_error()

        return TrayIcon

    def _provider_label(self, key: str) -> Callable[[object], str]:
        def label(_item) -> str:
            data = self.snapshot.get(key)
            name = by_key(key).name
            return name if data is None or data.available else t("menu.agent_missing", name=name)
        return label

    def _changed(self) -> None:
        """After a setting changed: save it, redraw right away and rebuild the menu texts.

        In the demo, settings only last for the session: nothing real is written."""
        if self.demo is None:
            self.cfg.save()
        self._last_key = None
        self._refresh_now.set()
        # pystray refreshes the menu after each callback.

    def _set(self, attribute: str, value: object) -> Callable[..., None]:
        def action(_icon, _item) -> None:
            setattr(self.cfg, attribute, value)
            if attribute == "language":
                i18n.set_language(str(value))
            if attribute == "low_alert":
                self.monitor.low_threshold = float(value)  # type: ignore[arg-type]
            self._changed()
        return action

    def _put_first(self, key: str) -> Callable[..., None]:
        def action(_icon, _item) -> None:
            self.cfg.order = move_first(self.cfg.ordered(), key)
            self._changed()
        return action

    def _toggle_history(self, _icon, _item) -> None:
        """Turning the history off also deletes it (in the demo, only the fake one is hidden)."""
        self.cfg.history = not self.cfg.history
        if self.demo is None:
            if self.cfg.history:
                self.history.load()
            elif not self.history.clear():
                dialogs.tell(t("history.clear_failed", path=self.history.path))
        self._changed()

    def _toggle(self, attribute: str) -> Callable[..., None]:
        def action(_icon, _item) -> None:
            setattr(self.cfg, attribute, not getattr(self.cfg, attribute))
            self._changed()
        return action

    def _toggle_provider(self, key: str) -> Callable[..., None]:
        def action(_icon, _item) -> None:
            self.cfg.toggle_provider(key)
            self._changed()
        return action

    def _toggle_autostart(self, _icon, _item) -> None:
        if self.demo is not None:
            return
        try:
            autostart.disable() if autostart.is_enabled() else autostart.enable()
        except OSError:
            dialogs.tell(t("autostart.failed"))

    def _connect_claude(self, _icon, _item) -> None:
        if self.demo is not None:
            return
        # A message box blocks: keep it off the menu thread.
        threading.Thread(target=statusline_setup.connect, args=(dialogs.ask_yes_no, dialogs.tell),
                         daemon=True).start()

    def _open_folder(self, _icon, _item) -> None:
        if self.demo is not None:
            return
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            os.startfile(str(paths.data_dir()))  # type: ignore[attr-defined]
        except (AttributeError, OSError):
            pass

    def _quit(self, _icon, _item) -> None:
        self._stop.set()
        self._sync_extra_icons(0)
        self.icon.stop()

    def _sync_extra_icons(self, wanted: int) -> None:
        """Starts or stops the extra icons so that there are `wanted` of them (each runs in its
        own thread, with the same menu as the first icon)."""
        import pystray

        with self._extra_lock:
            while len(self.extra_icons) > wanted:
                icon = self.extra_icons.pop()
                for _ in range(40):  # its window must exist to receive the stop message
                    if getattr(icon, "_hwnd", True):
                        break
                    time.sleep(0.05)
                try:
                    icon.stop()
                except Exception:
                    self._note_error()
            while len(self.extra_icons) < wanted and not self._stop.is_set():
                index = len(self.extra_icons) + 1
                icon = self._icon_class(pystray.Icon)(f"quota-tray-{index}", self._blank(), "Quota-Tray",
                                                       self._menu())
                icon.run_detached()
                self.extra_icons.append(icon)
                self._last_key = None  # the new icon gets its image at the next tick

    def _blank(self):
        return render_icon([], self.size, self._style())

    # ----- events -----

    def _shown_names(self) -> set:
        return {p.name for p in self.visible()}

    def _handle_events(self, events: Sequence[Event], now: float) -> None:
        shown = self._shown_names()
        for event in events:
            if event.provider not in shown:
                continue  # hidden providers stay silent
            if event.kind == "reset":
                self.flash_until = now + FLASH_SECONDS
                self.flash_key = event.provider.lower()
            if self.cfg.sound:
                sounds.play(event.kind)
            if self.cfg.notifications:
                self._notify(event, now)

    def _notify(self, event: Event, now: float) -> None:
        window = window_short(event.window)
        if event.kind == "reset":
            text = t("notify.reset", name=event.provider, window=window)
        elif event.resets_at is not None and event.resets_at > now:
            text = t("notify.low_reset", name=event.provider, window=window, when=fmt_clock(event.resets_at, now),
                     n=self.cfg.low_alert)
        else:
            text = t("notify.low", name=event.provider, window=window, n=self.cfg.low_alert)
        try:
            self.icon.notify(text, "Quota-Tray")
        except Exception:  # notifications are a bonus: never let them break the loop
            pass

    # ----- loop -----

    def _next_reset(self, now: float) -> Optional[float]:
        """Earliest known reset time still ahead: the data is re-read right then."""
        upcoming = [w.resets_at for p in self.snapshot.providers for _, w in p.windows()
                    if w.resets_at is not None and w.resets_at > now]
        return min(upcoming) if upcoming else None

    def _poll(self, now: float) -> None:
        before = [(p.key, p.available) for p in self.snapshot.providers]
        previous = self.snapshot.get("claude")
        self.snapshot, events = self.monitor.poll(now)
        current = self.snapshot.get("claude")
        if self.flash_key == "claude" and previous and current and previous.profile != current.profile:
            self.flash_until = 0.0
        self._handle_events(events, now)  # alerts first: nothing after can make them be lost
        if self._menu_dirty.is_set() or [(p.key, p.available) for p in self.snapshot.providers] != before:
            self._update_menu()  # e.g. Gemini found after its first (background) check
        self._next_poll_at = self._next_reset(now)
        self._apply_tooltips(now)
        if self.cfg.history and self.demo is None:
            self.history.record(self.snapshot.providers, now)

    def _check_active(self, now: float) -> None:
        key = foreground_provider()
        if key is not None:
            self.active_key = key
            self.active_until = now + ACTIVE_HOLD_SECONDS

    def _loop(self) -> None:
        last_poll = last_active = 0.0
        while not self._stop.is_set():
            now = time.time()
            if self.cfg.follow_active and self.demo is None and now - last_active >= ACTIVE_CHECK_SECONDS:
                last_active = now
                try:
                    self._check_active(now)
                except Exception:  # detection is a bonus: never let it break the loop
                    pass
            at_reset = self._next_poll_at is not None and now >= self._next_poll_at
            if at_reset or self._refresh_now.is_set() or now - last_poll >= POLL_SECONDS:
                if self._refresh_now.is_set():
                    forget_listing()  # asked by the user: look for new Codex sessions right away
                self._refresh_now.clear()
                last_poll = now
                try:
                    self._poll(now)
                except Exception:  # the loop must never stop
                    self._note_error()
            try:
                self._draw(now)
            except Exception:  # a drawing error must not stop the updates: note it once, retry
                self._last_key = None
                self._note_error()
            self._stop.wait(TICK_SECONDS)

    def _draw(self, now: float) -> None:
        slots = len(self._slots(now))
        if len(self.extra_icons) != slots - 1:
            self._sync_extra_icons(slots - 1)
            self._apply_tooltips(now)
        with self._extra_lock:
            icons = [self.icon] + list(self.extra_icons)
        for icon, image in zip(icons, self._new_images(now)):
            if image is not None:
                icon.icon = image  # an extra icon shows itself once its own thread has started

    def _apply_tooltips(self, now: float) -> None:
        with self._extra_lock:
            icons = [self.icon] + list(self.extra_icons)
        for icon, text in zip(icons, self._slot_tooltips(now)):
            icon.title = text

    def _note_error(self) -> None:
        """Writes the first unexpected error of the loop to error.log (the app has no console)."""
        if self._error_noted:
            return
        self._error_noted = True
        try:
            import traceback

            paths.data_dir().mkdir(parents=True, exist_ok=True)
            paths.error_log().write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass

    def run(self) -> None:
        import pystray

        now = time.time()
        self.snapshot, first_events = self.monitor.poll(now)
        self._next_poll_at = self._next_reset(now)
        frame, _ = self._slots(now)[0]
        icon_class = self._icon_class(pystray.Icon)
        image = render_icon([icon_item(p, now) for p in frame], self.size, self._style())
        self.icon = icon_class("quota-tray", image, self._slot_tooltips(now)[0], self._menu())

        def setup(icon) -> None:
            icon.visible = True
            self._handle_events(first_events, time.time())  # e.g. a quota already low at startup
            self._loop_thread = threading.Thread(target=self._loop, daemon=True)
            self._loop_thread.start()

        self.ui.start()
        self.icon.run(setup=setup)
        self._stop.set()
        self._sync_extra_icons(0)
        stop_running()  # no Gemini CLI outlives the app
        if self._loop_thread is not None:
            self._loop_thread.join(timeout=2)
        self.ui.stop()
        self.ui.join(timeout=2)


def _round(value: Optional[float]) -> Optional[int]:
    return None if value is None else round(value)
