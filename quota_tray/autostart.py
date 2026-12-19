"""Start with Windows, through a small script in the user's Startup folder."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from . import launcher

SCRIPT_NAME = "Quota-Tray.vbs"


def startup_dir() -> Optional[Path]:
    """The user's Startup folder, or None if it cannot be found (never a relative path)."""
    appdata = os.environ.get("APPDATA", "")
    if not appdata or not os.path.isabs(appdata):
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _script() -> Optional[Path]:
    folder = startup_dir()
    return folder / SCRIPT_NAME if folder else None


def is_enabled() -> bool:
    script = _script()
    return script is not None and script.exists()


def enable() -> None:
    """Writes the script (UTF-16, which Windows Script Host reads correctly for any path). Raises OSError."""
    script = _script()
    if script is None:
        raise OSError("the Windows Startup folder could not be found")
    command = " ".join('"%s"' % part for part in launcher.command(windowless=True))
    content = 'CreateObject("Wscript.Shell").Run "%s", 0, False\r\n' % command.replace('"', '""')
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(content, encoding="utf-16", newline="")  # "\r\n" kept as is, not doubled


def disable() -> None:
    """Removes the script. Raises OSError if it exists but cannot be removed."""
    script = _script()
    if script is None:
        return
    try:
        script.unlink()
    except FileNotFoundError:
        pass
