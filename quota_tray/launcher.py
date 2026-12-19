"""How to start this app again: from source (`run.pyw`) or as a packaged .exe."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List


def is_frozen() -> bool:
    """True when running as the packaged .exe."""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Folder of the .exe, or of the source checkout."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def command(*args: str, windowless: bool = False) -> List[str]:
    """Command line that starts this app with the given arguments."""
    if is_frozen():
        return [sys.executable, *args]
    python = Path(sys.executable)
    if windowless and python.with_name("pythonw.exe").exists():
        python = python.with_name("pythonw.exe")
    return [str(python), str(app_dir() / "run.pyw"), *args]


def command_string(*args: str) -> str:
    """The same command as one string for a settings file (forward slashes work in bash, cmd and Windows)."""
    parts = command(*args)
    program_count = len(parts) - len(args)
    quoted = ['"%s"' % Path(part).as_posix() for part in parts[:program_count]]
    return " ".join(quoted + list(args))
