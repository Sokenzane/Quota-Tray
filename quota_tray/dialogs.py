"""Native Windows message boxes (no extra window system needed)."""
from __future__ import annotations

TITLE = "Quota-Tray"
_MB_YESNO = 0x04
_MB_ICONQUESTION = 0x20
_MB_ICONINFORMATION = 0x40
_MB_TOPMOST = 0x40000
_IDYES = 6


def ask_yes_no(text: str) -> bool:
    try:
        import ctypes

        flags = _MB_YESNO | _MB_ICONQUESTION | _MB_TOPMOST
        return ctypes.windll.user32.MessageBoxW(0, text, TITLE, flags) == _IDYES  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return False


def tell(text: str) -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, text, TITLE, _MB_ICONINFORMATION | _MB_TOPMOST)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        pass
