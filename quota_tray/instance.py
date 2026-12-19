"""Keeps a single copy of the app running, with a file lock."""
from __future__ import annotations

import os

from . import paths


class SingleInstance:
    def __init__(self) -> None:
        self._handle = None

    def acquire(self) -> bool:
        """True if this is the only running copy (the lock lasts until the process ends)."""
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            self._handle = open(paths.data_dir() / "instance.lock", "a+")
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self._handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False
