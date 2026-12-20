"""A short local history of the quotas, for the small charts in the details window.

One line of JSON per reading in `history.jsonl` (settings folder): time (Unix seconds),
provider key (including the Claude profile id) and the limiting remaining % (the figure the icon shows). Nothing else is kept,
for KEEP_DAYS days; delete the file to clear it. Nothing leaves the PC.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import paths
from .model import ProviderData
from .providers import KEYS

KEEP_DAYS = 8
EVERY_SECONDS = 5 * 60  # a reading per provider every 5 minutes...
ON_CHANGE_SECONDS = 60  # ...or sooner when the figure moved by one point or more
PRUNE_EVERY_SECONDS = 3600  # old readings are dropped at least hourly, so none outlives KEEP_DAYS by much

Point = Tuple[float, float]  # (time, remaining %)


class History:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or paths.data_dir() / "history.jsonl"
        self._points: Dict[str, List[Point]] = defaultdict(list)
        self._last: Dict[str, Tuple[float, Optional[float]]] = {}
        self._pruned_at = 0.0
        self._lock = threading.Lock()  # record() runs in the app loop, clear() from the menu
        self._enabled = True
        self._loaded = False  # the file was read: until then it is only appended to, never rewritten

    def load(self, now: Optional[float] = None) -> None:
        """Reads the file and drops what is too old (or not valid). A file that cannot be read is
        left untouched (new readings are only appended to it) and read again later, so a passing
        read error never wipes good readings."""
        now = time.time() if now is None else now
        with self._lock:
            self._enabled = True
            self._points.clear()
            self._last.clear()
            self._loaded = False
            self._pruned_at = now
            self._read_file(now)

    def _read_file(self, now: float) -> None:
        """Replaces the readings in memory by the file's (which also holds those appended since)."""
        cutoff = now - KEEP_DAYS * 86400
        try:
            text = self.path.read_bytes().decode("utf-8", "replace")
        except FileNotFoundError:
            text = ""
        except OSError:
            return  # try again at the next prune
        self._points.clear()
        self._last.clear()
        for line in text.splitlines():
            point = _parse(line, cutoff, now)
            if point is not None:
                self._points[point[0]].append(point[1])
        for key, points in self._points.items():
            points.sort()
            self._last[key] = points[-1]
        self._loaded = True
        self._rewrite()

    def record(self, providers: Sequence[ProviderData], now: float) -> None:
        """Adds a reading for each provider with data, if it is due."""
        with self._lock:
            if self._enabled:
                self._record(providers, now)

    def _record(self, providers: Sequence[ProviderData], now: float) -> None:
        lines = []
        for provider in providers:
            limiting = provider.limiting(now)
            if limiting is None or limiting[1].estimated(now):
                continue  # an assumed 100 % after a reset is not a reading: it never enters the chart
            value = limiting[1].remaining(now)
            last_time, last_value = self._last.get(provider.series_key, (0.0, None))
            moved = last_value is None or abs(value - last_value) >= 1
            if now - last_time < (ON_CHANGE_SECONDS if moved else EVERY_SECONDS):
                continue
            value = round(value, 1)
            self._points[provider.series_key].append((now, value))
            self._last[provider.series_key] = (now, value)
            lines.append(json.dumps({"t": round(now), "k": provider.series_key, "v": value}))
        if lines:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.path, "ab+") as out:
                    out.seek(0, 2)
                    prefix = b""
                    if out.tell() > 0:  # a file not ending with a line break gets one first
                        out.seek(-1, 2)
                        prefix = b"" if out.read(1) == b"\n" else b"\n"
                    out.seek(0, 2)
                    out.write(prefix + ("\n".join(lines) + "\n").encode("utf-8"))
            except OSError:
                pass
        if now - self._pruned_at > PRUNE_EVERY_SECONDS:
            self._prune(now)

    def series(self, key: str, since: float) -> List[Point]:
        """Readings of one provider from `since` on, oldest first."""
        with self._lock:
            return [point for point in self._points.get(key, []) if point[0] >= since]

    def _prune(self, now: float) -> None:
        if not self._loaded:
            self._pruned_at = now
            self._read_file(now)  # the file could not be read so far: read it, never overwrite it
            return
        cutoff = now - KEEP_DAYS * 86400
        for key in list(self._points):
            self._points[key] = [p for p in self._points[key] if p[0] >= cutoff]
        self._pruned_at = now
        self._rewrite()

    def _rewrite(self) -> None:
        """Rewrites the file with what is kept (atomic, so a crash never loses everything)."""
        entries = sorted((stamp, key, value) for key, points in self._points.items() for stamp, value in points)
        temp = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text("".join(json.dumps({"t": round(t), "k": k, "v": v}) + "\n" for t, k, v in entries),
                            encoding="utf-8")
            temp.replace(self.path)
        except OSError:
            try:
                temp.unlink()
            except OSError:
                pass

    def clear(self) -> bool:
        """Forgets every reading and deletes the file. Returns False if the file could not be deleted."""
        with self._lock:
            self._enabled = False  # no reading recorded in the meantime can bring the file back
            self._loaded = True
            self._points.clear()
            self._last.clear()
            ok = True
            for path in (self.path, self.path.with_suffix(".tmp")):
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                except OSError:
                    ok = False
            return ok


def _parse(line: str, cutoff: float, now: float) -> Optional[Tuple[str, Point]]:
    """(provider key, (time, value)) from one line of the file, or None if it is not valid."""
    try:
        entry = json.loads(line)
        stamp, key, value = float(entry["t"]), entry["k"], entry["v"]
    except (ValueError, KeyError, TypeError, OverflowError):
        return None
    if not math.isfinite(stamp):
        return None
    if not isinstance(key, str) or (key not in KEYS and not re.fullmatch(r"claude-(default|[0-9a-f]{12})", key)):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not (cutoff <= stamp <= now + 60 and 0 <= value <= 100):
        return None
    return key, (stamp, float(value))
