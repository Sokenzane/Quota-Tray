"""Tray application: icon, tooltip, menu, sounds and the reset flash."""
from __future__ import annotations

import os
import threading
import time
from typing import Callable, List, Optional, Tuple

from . import autostart, dialogs, i18n, paths, sounds, statusline_setup
from .claude_reader import read_claude
from .codex_reader import read_codex
from .config import Config
from .detail_ui import DetailUI
from .formatting import tooltip
from .i18n import t
from .icon import render_icon
from .logos import load_logos
from .model import CHATGPT, CLAUDE, ProviderData, Snapshot, Window
from .monitor import Event, Monitor

POLL_SECONDS = 20
FLASH_SECONDS = 10
TICK_SECONDS = 0.5  # how often the icon is checked for changes and the flash is toggled


def tray_icon_size() -> int:
    """Size in pixels Windows uses for tray icons (16 at 100 % scaling)."""
    try:
        import ctypes

        return int(ctypes.windll.user32.GetSystemMetrics(49)) or 16  # type: ignore[attr-defined]  # SM_CXSMICON
    except (AttributeError, OSError):
        return 16


def demo_readers(start: float) -> Tuple[Callable[[], ProviderData], Callable[[], ProviderData]]:
    """Fake data for --demo: Claude's 5 h window resets 8 seconds after the start."""
    def claude() -> ProviderData:
        return ProviderData(CLAUDE, Window(28, start + 8), Window(39, start + 3 * 86400), start)

    def chatgpt() -> ProviderData:
        return ProviderData(CHATGPT, Window(60, start + 3600), Window(15, start + 5 * 86400), start)

    return claude, chatgpt


class TrayApp:
    def __init__(self, demo: bool = False) -> None:
        self.cfg = Config.load()
        if demo:
            read_claude_fn, read_chatgpt_fn = demo_readers(time.time())
        else:
            def read_claude_fn() -> ProviderData:
                return read_claude(paths.claude_file())

            def read_chatgpt_fn() -> ProviderData:
                return read_codex(paths.codex_sessions_dir())
        self.monitor = Monitor(read_claude_fn, read_chatgpt_fn)
        self.snapshot = Snapshot(ProviderData(CLAUDE), ProviderData(CHATGPT))
        self.size = tray_icon_size()
        self.flash_until = 0.0
        self.icon = None
        self.ui = DetailUI(lambda: self.snapshot, load_logos())
        self._stop = threading.Event()
        self._refresh_now = threading.Event()
        self._last_key: Optional[tuple] = None
        self._next_poll_at: Optional[float] = None  # exact time of the next known reset

    # ----- menu (pystray calls each action with the icon and the item) -----

    def _menu(self):
        import pystray

        item = pystray.MenuItem
        languages = pystray.Menu(
            item(lambda _i: t("lang.auto"), self._language_action("auto"),
                 checked=lambda _i: self.cfg.language == "auto", radio=True),
            item("English", self._language_action("en"),
                 checked=lambda _i: self.cfg.language == "en", radio=True),
            item("Français", self._language_action("fr"),
                 checked=lambda _i: self.cfg.language == "fr", radio=True),
        )
        return pystray.Menu(
            item(lambda _i: t("menu.details"), lambda _icon, _item: self.ui.toggle(), default=True),
            item(lambda _i: t("menu.refresh"), lambda _icon, _item: self._refresh_now.set()),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.sound"), self._toggle_sound, checked=lambda _i: self.cfg.sound),
            item(lambda _i: t("menu.autostart"), self._toggle_autostart,
                 checked=lambda _i: autostart.is_enabled()),
            item(lambda _i: t("menu.connect_claude"), self._connect_claude),
            item(lambda _i: t("menu.language"), languages),
            item(lambda _i: t("menu.open_folder"), self._open_folder),
            pystray.Menu.SEPARATOR,
            item(lambda _i: t("menu.quit"), self._quit),
        )

    def _language_action(self, code: str) -> Callable[..., None]:
        def action(_icon, _item) -> None:
            self.cfg.language = code
            self.cfg.save()
            i18n.set_language(code)
            self._refresh_now.set()  # rebuilds the tooltip in the new language
            self.icon.update_menu()
        return action

    def _toggle_sound(self, _icon, _item) -> None:
        self.cfg.sound = not self.cfg.sound
        self.cfg.save()

    @staticmethod
    def _toggle_autostart(_icon, _item) -> None:
        autostart.disable() if autostart.is_enabled() else autostart.enable()

    @staticmethod
    def _connect_claude(_icon, _item) -> None:
        # A message box blocks: keep it off the menu thread.
        threading.Thread(target=statusline_setup.connect, args=(dialogs.ask_yes_no, dialogs.tell),
                         daemon=True).start()

    @staticmethod
    def _open_folder(_icon, _item) -> None:
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            os.startfile(str(paths.data_dir()))  # type: ignore[attr-defined]
        except (AttributeError, OSError):
            pass

    def _quit(self, _icon, _item) -> None:
        self._stop.set()
        self.icon.stop()

    # ----- events and icon -----

    def _handle_events(self, events: List[Event], now: float) -> None:
        for event in events:
            if event.kind == "reset":
                self.flash_until = now + FLASH_SECONDS
            if self.cfg.sound:
                sounds.play(event.kind)

    def _remaining(self, now: float) -> Tuple[Optional[float], Optional[float]]:
        return (self.snapshot.claude.icon_remaining(now), self.snapshot.chatgpt.icon_remaining(now))

    def _new_image(self, now: float):
        """The icon to show, or None if it would look the same as the current one."""
        flash = now < self.flash_until and int(now * 2) % 2 == 0
        claude, chatgpt = self._remaining(now)
        key = (None if claude is None else round(claude), None if chatgpt is None else round(chatgpt), flash)
        if key == self._last_key:
            return None
        self._last_key = key
        return render_icon(claude, chatgpt, self.size, flash)

    def _next_reset(self, now: float) -> Optional[float]:
        """Earliest known reset time still ahead: the data is re-read right then."""
        upcoming = [w.resets_at for p in self.snapshot.providers() for _, w in p.windows()
                    if w.resets_at is not None and w.resets_at > now]
        return min(upcoming) if upcoming else None

    def _poll(self, now: float) -> None:
        self.snapshot, events = self.monitor.poll(now)
        self._handle_events(events, now)
        self._next_poll_at = self._next_reset(now)
        self.icon.title = tooltip(self.snapshot, now)

    def _loop(self) -> None:
        last_poll = 0.0
        while not self._stop.is_set():
            now = time.time()
            at_reset = self._next_poll_at is not None and now >= self._next_poll_at
            if at_reset or self._refresh_now.is_set() or now - last_poll >= POLL_SECONDS:
                self._refresh_now.clear()
                last_poll = now
                try:
                    self._poll(now)
                except Exception:  # the loop must never stop
                    pass
            image = self._new_image(now)
            if image is not None:
                self.icon.icon = image
            self._stop.wait(TICK_SECONDS)

    def run(self) -> None:
        import pystray

        now = time.time()
        self.snapshot, _ = self.monitor.poll(now)
        self._next_poll_at = self._next_reset(now)
        claude, chatgpt = self._remaining(now)
        self.icon = pystray.Icon("quota-tray", render_icon(claude, chatgpt, self.size),
                                 tooltip(self.snapshot, now), self._menu())
        self.ui.start()
        threading.Thread(target=self._loop, daemon=True).start()
        self.icon.run()
        self._stop.set()
        self.ui.stop()
