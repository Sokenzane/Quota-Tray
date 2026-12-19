"""Keeps a single copy of the app running, with a lock held for the whole run."""
from __future__ import annotations

import os
from typing import IO, Optional

from . import paths


class SingleInstance:
    """Hold the object (and so the lock) until the app exits, then call release()."""

    def __init__(self) -> None:
        self._handle: Optional[IO[str]] = None
        self._mutex: Optional[int] = None

    def _acquire_mutex(self) -> bool:
        """Windows named mutex for this settings folder."""
        import ctypes
        import hashlib
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        folder = os.path.normcase(os.path.abspath(str(paths.data_dir())))
        name = "Local\\QuotaTray-" + hashlib.sha256(folder.encode("utf-8", "replace")).hexdigest()[:16]
        handle = kernel32.CreateMutexW(None, False, name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS: another copy holds it
            kernel32.CloseHandle(wintypes.HANDLE(handle))
            return False
        self._mutex = handle
        return True

    def acquire(self) -> bool:
        """True if this is the only running copy. The lock lasts until release() or the end of the process.

        On Windows a named system lock is used (one per settings folder): it works even when the
        settings folder cannot be written. Elsewhere, a lock on `instance.lock`."""
        if os.name == "nt":
            return self._acquire_mutex()
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            handle = open(paths.data_dir() / "instance.lock", "a+")
        except OSError:
            return True  # development only: better run than refuse to start
        try:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False  # another copy holds the lock
        self._handle = handle
        return True

    def release(self) -> None:
        if self._mutex is not None:
            import ctypes

            ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(self._mutex))
            self._mutex = None
        if self._handle is None:
            return
        self._handle.close()  # closing the file releases its lock
        self._handle = None
