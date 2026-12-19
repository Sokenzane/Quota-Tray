"""Start with Windows, through a small script in the user's Startup folder."""
from __future__ import annotations

import os
from pathlib import Path

from . import launcher

SCRIPT_NAME = "Quota-Tray.vbs"


def startup_dir() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _script() -> Path:
    return startup_dir() / SCRIPT_NAME


def is_enabled() -> bool:
    return _script().exists()


def enable() -> None:
    command = " ".join('"%s"' % part for part in launcher.command(windowless=True))
    content = 'CreateObject("Wscript.Shell").Run "%s", 0, False\r\n' % command.replace('"', '""')
    startup_dir().mkdir(parents=True, exist_ok=True)
    _script().write_text(content, encoding="utf-8")


def disable() -> None:
    try:
        _script().unlink()
    except FileNotFoundError:
        pass
