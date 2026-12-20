"""Small details window (tkinter), opened by a left click on the tray icon."""
from __future__ import annotations

import queue
import threading
import time
from typing import Callable, List, Optional, Sequence, Tuple

from .formatting import fmt_age, fmt_clock, fmt_duration, fmt_pace, fmt_remaining, window_long
from .i18n import t
from .icon import color_for, logo_image
from .model import STALE_SECONDS, ProviderData, Window
from .providers import by_key, color_of

BG = "#1f2328"
FG = "#e6edf3"
MUTED = "#9aa1ab"
WARNING = "#f0a030"
TRACK = "#3a3f46"
BORDER = "#3d444d"
SEPARATOR = "#30363d"  # thin line between providers, just lighter than the background
FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI", 11, "bold")
REFRESH_MS = 5000
SPI_GETWORKAREA = 0x0030


def _open(url: str) -> None:
    """Opens an official usage page in the default browser (only http(s) links are allowed)."""
    if url.startswith("https://"):
        import webbrowser

        webbrowser.open(url)


def _hex(rgba: tuple) -> str:
    return "#%02x%02x%02x" % rgba[:3]


def _work_area() -> Optional[tuple]:
    """Work area (without the taskbar) of the monitor under the mouse, where the tray icon was
    just clicked, as (left, top, right, bottom); None if unknown."""
    try:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        user32.MonitorFromPoint.argtypes = (wintypes.POINT, wintypes.DWORD)
        user32.MonitorFromPoint.restype = wintypes.HMONITOR
        user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(MONITORINFO))
        user32.GetMonitorInfoW.restype = wintypes.BOOL
        point = wintypes.POINT()
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetCursorPos(ctypes.byref(point)):
            monitor = user32.MonitorFromPoint(point, 2)  # MONITOR_DEFAULTTONEAREST
            if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                work = info.rcWork
                return work.left, work.top, work.right, work.bottom
        rect = wintypes.RECT()
        user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
        return rect.left, rect.top, rect.right, rect.bottom
    except (AttributeError, OSError):
        return None


class DetailUI(threading.Thread):
    """Runs Tk in its own thread; other threads talk to it through a command queue."""

    def __init__(self, get_providers: Callable[[], Sequence[ProviderData]],
                 get_series: Callable[[str], List[Tuple[float, float]]] = lambda _key: []):
        super().__init__(daemon=True)
        self._get_providers = get_providers
        self._get_series = get_series
        self._photos: list = []  # Tk keeps no reference to images: we do
        self._commands: "queue.Queue[str]" = queue.Queue()
        self._win = None
        self._frame = None
        self._canvas = None
        self._scrolls = False
        self._job = None
        self._opened_at = 0.0

    def toggle(self) -> None:
        self._commands.put("toggle")

    def stop(self) -> None:
        self._commands.put("stop")

    def run(self) -> None:
        import tkinter as tk

        self._tk = tk
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.after(100, self._pump)
        self._root.mainloop()

    def _pump(self) -> None:
        stop = False
        try:
            while True:
                command = self._commands.get_nowait()
                if command == "toggle":
                    self._close() if self._win is not None else self._open()
                elif command == "stop":
                    stop = True
        except queue.Empty:
            pass
        except Exception:  # a broken redraw must not stop the window from answering later
            self._close()
        finally:
            if stop:
                self._close()
                self._photos = []  # images and widgets are released here, in the Tk thread
                self._root.quit()
                self._root.destroy()  # Tk is torn down in its own thread
                self._root = None
                self._tk = None
            else:
                self._root.after(100, self._pump)

    def _scale(self) -> float:
        try:
            return max(1.0, self._root.winfo_fpixels("1i") / 96.0)
        except Exception:
            return 1.0

    def _open(self) -> None:
        tk = self._tk
        win = tk.Toplevel(self._root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=BG)
        self._win = win
        border = tk.Frame(win, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        border.pack(fill="both", expand=True)
        # Content inside a canvas, so that it can scroll when even the compact version is too tall.
        self._canvas = tk.Canvas(border, bg=BG, highlightthickness=0, bd=0)
        self._canvas.pack(fill="both", expand=True)
        self._frame = tk.Frame(self._canvas, bg=BG)
        self._canvas.create_window(0, 0, window=self._frame, anchor="nw")
        win.bind("<MouseWheel>", self._on_wheel)
        self._opened_at = time.time()
        self._area = _work_area()  # the screen of the tray, kept while the window is open
        win.bind("<Escape>", lambda _event: self._close())
        win.bind("<FocusOut>", self._on_focus_out)
        self._rebuild()
        win.focus_force()

    def _on_focus_out(self, _event) -> None:
        if self._win is not None and time.time() - self._opened_at > 0.4:
            self._close()

    def _close(self) -> None:
        if self._job is not None and self._win is not None:
            try:
                self._win.after_cancel(self._job)
            except Exception:
                pass
        self._job = None
        if self._win is not None:
            self._win.destroy()
        self._win = None
        self._frame = None
        self._canvas = None
        self._scrolls = False

    def _rebuild(self) -> None:
        if self._win is None or self._frame is None:
            return
        providers = self._get_providers()
        now = time.time()
        top = self._canvas.yview()[0] if self._canvas is not None else 0.0  # keep the reading position
        try:
            for compact in (False, True):  # if the full version does not fit the screen, a compact one
                for child in self._frame.winfo_children():
                    child.destroy()
                self._photos = []
                self._build(self._frame, providers, now, compact)
                if self._place(top):
                    break
        finally:
            if self._win is not None:
                self._job = self._win.after(REFRESH_MS, self._rebuild)

    def _place(self, top: float = 0.0) -> bool:
        """Bottom-right corner of the work area, just above the tray. False if it is too tall to fit
        (it is then kept inside the screen and its content scrolls with the mouse wheel)."""
        win = self._win
        win.update_idletasks()
        width, height = self._frame.winfo_reqwidth() + 2, self._frame.winfo_reqheight() + 2  # + border
        area = getattr(self, "_area", None) or (0, 0, win.winfo_screenwidth(), win.winfo_screenheight())
        margin = int(12 * self._scale())
        room = area[3] - area[1] - 2 * margin
        fits = height <= room
        height = min(height, room)
        self._scrolls = not fits
        self._canvas.configure(width=width - 2, height=height - 2,
                               scrollregion=(0, 0, self._frame.winfo_reqwidth(), self._frame.winfo_reqheight()))
        self._canvas.yview_moveto(top if not fits else 0)
        win.geometry(f"{width}x{height}+{area[2] - width - margin}+{max(area[1] + margin, area[3] - height - margin)}")
        return fits

    def _on_wheel(self, event) -> None:
        if getattr(self, "_scrolls", False):
            self._canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def _logo_photo(self, provider: ProviderData, side: int):
        """The provider's logo in its colour, or None (created in the Tk thread)."""
        image = logo_image(provider.key, side, color_of(provider.key))
        if image is None:
            return None
        try:
            from PIL import ImageTk

            photo = ImageTk.PhotoImage(image, master=self._root)
        except Exception:
            return None
        self._photos.append(photo)
        return photo

    def _build(self, frame, providers: Sequence[ProviderData], now: float, compact: bool = False) -> None:
        """Every provider; `compact` leaves out the forecasts and charts to save height."""
        scale = self._scale()
        for index, provider in enumerate(providers):
            if index > 0:  # a light line between providers, short of both edges
                self._tk.Frame(frame, bg=SEPARATOR, height=max(1, round(scale))).pack(
                    fill="x", padx=int(28 * scale), pady=(12, 0))
            block = self._tk.Frame(frame, bg=BG)
            block.pack(fill="x", padx=14, pady=(12, 0))
            self._build_header(block, provider, scale)
            if not provider.has_data():
                self._tk.Label(block, text=t("detail.no_data_" + provider.key), bg=BG, fg=MUTED,
                               font=FONT, anchor="w", justify="left",
                               wraplength=int(280 * scale)).pack(fill="x", pady=(2, 0))
                continue
            for key, window in provider.windows():
                self._build_window(block, key, window, now, scale, compact, provider.updated_at)
            if not compact:
                self._build_chart(block, provider, now, scale)
            self._build_footer(block, provider, now)
        self._tk.Frame(frame, bg=BG, height=12).pack()

    def _build_header(self, block, provider: ProviderData, scale: float) -> None:
        head = self._tk.Frame(block, bg=BG)
        head.pack(fill="x")
        logo = self._logo_photo(provider, int(18 * scale))
        if logo is not None:
            self._tk.Label(head, image=logo, bg=BG).pack(side="left", padx=(0, 6))
        name = self._tk.Label(head, text=provider.name, bg=BG, fg=FG, font=FONT_TITLE, anchor="w")
        name.pack(side="left")
        url = by_key(provider.key).usage_url
        if url:  # the name opens the service's own usage page
            arrow = self._tk.Label(head, text="↗", bg=BG, fg=MUTED, font=FONT)
            arrow.pack(side="left", padx=(4, 0))
            for widget in (name, arrow):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _event, link=url: _open(link))

    def _build_chart(self, block, provider: ProviderData, now: float, scale: float) -> None:
        """Small line of the limiting quota over the last day, from the local history."""
        span = 24 * 3600
        points = [(stamp, value) for stamp, value in self._get_series(provider.series_key) if stamp >= now - span]
        if len(points) < 2:
            return
        tk = self._tk
        width, height = int(220 * scale), int(28 * scale)
        row = tk.Frame(block, bg=BG)
        row.pack(fill="x", pady=(6, 0))
        tk.Label(row, text=t("detail.last_24h"), bg=BG, fg=MUTED, font=FONT_SMALL, width=11, anchor="w",
                 justify="left", wraplength=int(70 * scale)).pack(side="left")
        canvas = tk.Canvas(row, width=width, height=height, bg=BG, highlightthickness=0)
        canvas.pack(side="left", padx=(0, 8))
        canvas.create_line(0, height - 1, width, height - 1, fill=SEPARATOR)
        coords = []
        for stamp, value in points:
            coords += [(stamp - (now - span)) / span * (width - 1), (1 - value / 100) * (height - 3) + 1]
        canvas.create_line(*coords, fill=_hex(color_of(provider.key)), width=max(1, round(1.5 * scale)))

    def _build_window(self, block, key: str, window: Window, now: float, scale: float, compact: bool = False,
                      updated_at: Optional[float] = None) -> None:
        tk = self._tk
        remaining = window.remaining(now)
        bar_w, bar_h = int(220 * scale), int(10 * scale)
        row = tk.Frame(block, bg=BG)
        row.pack(fill="x", pady=(6, 0))
        tk.Label(row, text=window_long(key), bg=BG, fg=MUTED, font=FONT, width=9, anchor="w").pack(side="left")
        canvas = tk.Canvas(row, width=bar_w, height=bar_h, bg=TRACK, highlightthickness=0)
        canvas.pack(side="left", padx=(0, 8))
        canvas.create_rectangle(0, 0, int(bar_w * remaining / 100), bar_h, fill=_hex(color_for(remaining)), width=0)
        tk.Label(row, text=fmt_remaining(window, now), bg=BG, fg=FG, font=FONT, width=5, anchor="e").pack(side="left")
        notes = []
        if window.resets_at is not None:
            when = fmt_clock(window.resets_at, now)
            if window.resets_at > now:
                notes.append(t("detail.reset_at", when=when, delta=fmt_duration(window.resets_at - now)))
            else:
                notes.append(t("detail.reset_done_estimated", when=when))
        older = (window.measured_at is not None and updated_at is not None
                 and updated_at - window.measured_at > 60)
        if older:  # this window was missing from the latest reading: say how old its own figure is
            notes.append(t("detail.window_measured", age=fmt_age(now - window.measured_at)))
        for info in notes:
            tk.Label(block, text=info, bg=BG, fg=MUTED, font=FONT_SMALL, anchor="w").pack(
                fill="x", padx=(int(70 * scale), 0))
        if window.resets_at is None:
            return
        pace = None if compact else fmt_pace(window, key, now)
        if pace is not None:
            tk.Label(block, text=pace, bg=BG, fg=MUTED, font=FONT_SMALL, anchor="w").pack(
                fill="x", padx=(int(70 * scale), 0))

    def _build_footer(self, block, provider: ProviderData, now: float) -> None:
        age = provider.age(now)
        stale = age is not None and age > STALE_SECONDS
        if provider.key == "claude" and provider.updated_at is not None:
            # Claude figures only come from Claude Code in a terminal: say when that last happened.
            text = t("detail.claude_last_reading", when=fmt_clock(provider.updated_at, now), age=fmt_age(age))
        else:
            text = t("detail.data_age", age=fmt_age(age))
        self._tk.Label(block, text=text, bg=BG, fg=WARNING if stale else MUTED,
                       font=FONT_SMALL, anchor="w").pack(fill="x", pady=(4, 0))
