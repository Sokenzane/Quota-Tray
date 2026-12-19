"""Small parsing helpers shared by the readers."""
from __future__ import annotations

import math
import os
import subprocess
import threading
from datetime import datetime
from typing import Optional

# Accepted range for timestamps: 2001 to 2100. Larger numbers are taken as milliseconds.
MIN_EPOCH = 1_000_000_000.0
MAX_EPOCH = 4_102_444_800.0


def is_number(value: object) -> bool:
    """True for ints and floats (booleans do not count)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def to_epoch(value: object) -> Optional[float]:
    """Unix seconds from a number (seconds or milliseconds) or an ISO 8601 string, otherwise None.

    Values that are not finite or fall outside 2001-2100 are refused, so that a strange date can
    never break the formatting of times further on.
    """
    if is_number(value):
        try:
            stamp = float(value)  # type: ignore[arg-type]
        except OverflowError:  # an integer too large for a float
            return None
        if math.isfinite(stamp) and stamp > MAX_EPOCH:
            stamp /= 1000.0  # milliseconds
    elif isinstance(value, str):
        try:
            stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00")).timestamp()
        except (ValueError, OverflowError, OSError):
            return None
    else:
        return None
    return stamp if math.isfinite(stamp) and MIN_EPOCH <= stamp <= MAX_EPOCH else None


def percent(value: object) -> Optional[float]:
    """A percentage between 0 and 100 as a float, otherwise None (also for huge or odd numbers)."""
    if not is_number(value):
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except OverflowError:
        return None
    return number if math.isfinite(number) and 0 <= number <= 100 else None


class Command:
    """The caller owns communication. Other threads can only stop the process tree."""

    def __init__(self, args, **kwargs):
        self._lock = threading.Lock()
        self._closed = False
        if os.name == "nt":
            from . import winjob

            flags = subprocess.CREATE_NO_WINDOW | 4  # CREATE_SUSPENDED
            self.process = subprocess.Popen(args, creationflags=flags, **kwargs)
            try:
                self._job = winjob.attach(self.process)
            except BaseException:
                self.process.kill()
                self.process.communicate(timeout=2)
                raise
        else:
            self.process = subprocess.Popen(args, start_new_session=True, **kwargs)

    def stop(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            if os.name == "nt":
                from . import winjob

                winjob.close(self._job)
            else:
                import signal

                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def output(self, timeout: float, data: Optional[bytes] = None) -> Optional[str]:
        try:
            out, _ = self.process.communicate(data, timeout=timeout)
            if self.process.returncode == 0:
                return out.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError, ValueError):
            self.stop()
            try:
                self.process.communicate(timeout=2)  # finish draining on the same thread
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
        finally:
            self.stop()  # close the job even when the parent exited successfully
        return None
