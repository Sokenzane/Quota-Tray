"""Small details window (tkinter), opened by a left click on the tray icon."""
from __future__ import annotations

import queue
import threading
import time
from typing import Callable, Dict, Optional

from .formatting import fmt_age, fmt_clock, fmt_duration, fmt_percent, window_long
from .i18n import t
from .icon import color_for
from .model import STALE_SECONDS, ProviderData, Snapshot, Window

BG = "#1f2328"
FG = "#e6edf3"
MUTED = "#9aa1ab"
WARNING = "#f0a030"
TRACK = "#3a3f46"
BORDER = "#3d444d"
FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI", 11, "bold")
REFRESH_MS = 5000
SPI_GETWORKAREA = 0x0030


def _hex(rgba: tuple) -> str:
    return "#%02x%02x%02x" % rgba[:3]


def _work_area() -> Optional[tuple]:
    """Desktop work area (without the taskbar) as (left, top, right, bottom), or None."""
    try:
        import ctypes
        from ctypes import wintypes

        rect = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)  # type: ignore[attr-defined]
        return rect.left, rect.top, rect.right, rect.bottom
    except (AttributeError, OSError):
        return None


class DetailUI(threading.Thread):
    """Runs Tk in its own thread; other threads talk to it through a command queue."""

    def __init__(self, get_snapshot: Callable[[], Snapshot], logos: Optional[Dict[str, object]] = None):
        super().__init__(daemon=True)
        self._get_snapshot = get_snapshot
        self._logos = logos
        self._photos: list = []  # Tk keeps no reference to images: we do
        self._commands: "queue.Queue[str]" = queue.Queue()
        self._win = None
        self._frame = None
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
        if stop:
            self._root.quit()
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
        self._frame = tk.Frame(win, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        self._frame.pack(fill="both", expand=True)
        self._opened_at = time.time()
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

    def _rebuild(self) -> None:
        if self._win is None or self._frame is None:
            return
        for child in self._frame.winfo_children():
            child.destroy()
        self._photos = []
        self._build(self._frame, self._get_snapshot(), time.time())
        self._place()
        self._job = self._win.after(REFRESH_MS, self._rebuild)

    def _place(self) -> None:
        """Bottom-right corner of the work area, just above the tray."""
        win = self._win
        win.update_idletasks()
        width, height = win.winfo_reqwidth(), win.winfo_reqheight()
        area = _work_area() or (0, 0, win.winfo_screenwidth(), win.winfo_screenheight())
        margin = int(12 * self._scale())
        win.geometry(f"{width}x{height}+{area[2] - width - margin}+{area[3] - height - margin}")

    def _logo_photo(self, provider: ProviderData, side: int):
        """The provider's logo as a light silhouette, or None (created in the Tk thread)."""
        logo = (self._logos or {}).get(provider.name.lower())
        if logo is None:
            return None
        try:
            from PIL import Image, ImageOps, ImageTk

            fitted = ImageOps.contain(logo, (side, side), Image.LANCZOS)
            tinted = Image.new("RGBA", fitted.size, (230, 237, 243, 255))
            tinted.putalpha(fitted.getchannel("A"))
            photo = ImageTk.PhotoImage(tinted, master=self._root)
        except Exception:
            return None
        self._photos.append(photo)
        return photo

    def _build(self, frame, snapshot: Snapshot, now: float) -> None:
        scale = self._scale()
        for provider in snapshot.providers():
            block = self._tk.Frame(frame, bg=BG)
            block.pack(fill="x", padx=14, pady=(12, 0))
            self._build_header(block, provider, scale)
            if not provider.has_data():
                self._tk.Label(block, text=t("detail.no_data_" + provider.name.lower()), bg=BG, fg=MUTED,
                               font=FONT, anchor="w", justify="left",
                               wraplength=int(280 * scale)).pack(fill="x", pady=(2, 0))
                continue
            for key, window in provider.windows():
                self._build_window(block, key, window, now, scale)
            self._build_footer(block, provider, now)
        self._tk.Frame(frame, bg=BG, height=12).pack()

    def _build_header(self, block, provider: ProviderData, scale: float) -> None:
        head = self._tk.Frame(block, bg=BG)
        head.pack(fill="x")
        logo = self._logo_photo(provider, int(18 * scale))
        if logo is not None:
            self._tk.Label(head, image=logo, bg=BG).pack(side="left", padx=(0, 6))
        self._tk.Label(head, text=provider.name, bg=BG, fg=FG, font=FONT_TITLE, anchor="w").pack(side="left")

    def _build_window(self, block, key: str, window: Window, now: float, scale: float) -> None:
        tk = self._tk
        remaining = window.remaining(now)
        bar_w, bar_h = int(220 * scale), int(10 * scale)
        row = tk.Frame(block, bg=BG)
        row.pack(fill="x", pady=(6, 0))
        tk.Label(row, text=window_long(key), bg=BG, fg=MUTED, font=FONT, width=9, anchor="w").pack(side="left")
        canvas = tk.Canvas(row, width=bar_w, height=bar_h, bg=TRACK, highlightthickness=0)
        canvas.pack(side="left", padx=(0, 8))
        canvas.create_rectangle(0, 0, int(bar_w * remaining / 100), bar_h, fill=_hex(color_for(remaining)), width=0)
        tk.Label(row, text=fmt_percent(remaining), bg=BG, fg=FG, font=FONT, width=5, anchor="e").pack(side="left")
        if window.resets_at is None:
            return
        when = fmt_clock(window.resets_at, now)
        if window.resets_at > now:
            info = t("detail.reset_at", when=when, delta=fmt_duration(window.resets_at - now))
        else:
            info = t("detail.reset_done", when=when)
        tk.Label(block, text=info, bg=BG, fg=MUTED, font=FONT_SMALL, anchor="w").pack(
            fill="x", padx=(int(70 * scale), 0))

    def _build_footer(self, block, provider: ProviderData, now: float) -> None:
        age = provider.age(now)
        stale = age is not None and age > STALE_SECONDS
        self._tk.Label(block, text=t("detail.data_age", age=fmt_age(age)), bg=BG, fg=WARNING if stale else MUTED,
                       font=FONT_SMALL, anchor="w").pack(fill="x", pady=(4, 0))
