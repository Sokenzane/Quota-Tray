"""Reads ChatGPT/Codex quota from Codex's local session files.

Only the end of the most recently written session files is read (it is held in memory just
long enough to find the quota and may contain conversation text); only the quota fields of
Codex's own events are used, and nothing else is kept.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .model import CHATGPT, ProviderData, Window
from .util import is_number, percent, to_epoch

TAIL_BYTES = 512 * 1024  # read from the end of a file...
MAX_TAIL_BYTES = 8 * 1024 * 1024  # ...going further back, up to this much, if no quota is found
FIVE_HOUR_MAX_MINUTES = 360
FILES_TO_TRY = 20  # newest session files looked at
LISTING_SECONDS = 15  # the list of session files is refreshed at most this often
MAIN_LIMIT = "codex"  # Codex's general quota (other ids are limits of one model family)

Found = Tuple[dict, Optional[float], float]  # rate_limits, event time, file modification time

_listing: Dict[Path, Tuple[float, List[Path]]] = {}


def _window(raw: object) -> Optional[Window]:
    used = percent(raw.get("used_percent")) if isinstance(raw, dict) else None
    if used is None:
        return None
    return Window(used, to_epoch(raw.get("resets_at")))


def _usable(limits: dict) -> bool:
    """A general quota block with at least one readable window."""
    limit_id = limits.get("limit_id")
    if limit_id is not None and limit_id != MAIN_LIMIT:
        return False
    return any(_window(limits.get(key)) is not None for key in ("primary", "secondary"))


def _rate_limits(event: object) -> Optional[dict]:
    """The quota block of a Codex token_count event (at its top level or in its payload), if usable.
    Quota-looking data inside tool output or other events is ignored."""
    if not isinstance(event, dict):
        return None
    # Either an old-style top-level token_count event, or an event_msg whose payload is one.
    holders = [event, event.get("payload") if event.get("type") == "event_msg" else None]
    for holder in holders:
        if not isinstance(holder, dict) or holder.get("type") != "token_count":
            continue
        limits = holder.get("rate_limits")
        if isinstance(limits, dict) and _usable(limits):
            return limits
    return None


def forget_listing() -> None:
    """Drop the cached list of session files (on a refresh asked by the user)."""
    _listing.clear()


def _tail_lines(path: Path, size: int) -> List[bytes]:
    """Complete lines in the last `size` bytes of the file (a line cut by the start is dropped)."""
    with open(path, "rb") as handle:
        handle.seek(0, 2)
        end = handle.tell()
        start = max(0, end - size)
        cut = False
        if start > 0:
            handle.seek(start - 1)
            cut = handle.read(1) != b"\n"  # did the block start in the middle of a line?
        handle.seek(start)
        lines = handle.read().split(b"\n")
    return lines[1:] if cut else lines


def _last_rate_limits(path: Path) -> Optional[Tuple[dict, Optional[float]]]:
    size = TAIL_BYTES
    while True:
        try:
            lines = _tail_lines(path, size)
            whole = path.stat().st_size <= size
        except OSError:
            return None
        for raw in reversed(lines):
            if b'"rate_limits"' not in raw:
                continue
            try:
                event = json.loads(raw)
            except ValueError:
                continue
            limits = _rate_limits(event)
            if limits:
                return limits, to_epoch(event.get("timestamp"))
        if whole or size >= MAX_TAIL_BYTES:
            return None
        size *= 4  # a long answer pushed the last quota further back: look again, wider


def _build(limits: dict, stamp: Optional[float], fallback_time: float) -> ProviderData:
    five: Optional[Window] = None
    seven: Optional[Window] = None
    for key in ("primary", "secondary"):
        raw = limits.get(key)
        window = _window(raw)
        if window is None:
            continue
        minutes = raw.get("window_minutes")  # type: ignore[union-attr]
        is_five = minutes <= FIVE_HOUR_MAX_MINUTES if is_number(minutes) else key == "primary"
        if is_five:
            five = five or window
        else:
            seven = seven or window
    return ProviderData(CHATGPT, five, seven, stamp if stamp is not None else fallback_time)


def _newest_files(root: Path, now: float) -> List[Path]:
    """Every session file, newest first by modification time (a long session keeps writing to
    the folder of the day it started, so folder names are not enough). Cached for LISTING_SECONDS."""
    cached = _listing.get(root)
    if cached is not None and now - cached[0] < LISTING_SECONDS:
        return cached[1]
    dated = []
    for path in root.rglob("rollout-*.jsonl"):
        try:
            dated.append((path.stat().st_mtime, path))
        except OSError:
            continue
    files = [path for _, path in sorted(dated, reverse=True)]
    _listing[root] = (now, files)
    return files


def read_codex(sessions_dir: Path, now: Optional[float] = None) -> ProviderData:
    """Latest known ChatGPT quota, or an empty ProviderData."""
    now = time.time() if now is None else now
    if not sessions_dir.is_dir():
        return ProviderData(CHATGPT, available=False)  # Codex has never run on this PC
    try:
        files = _newest_files(sessions_dir, now)
    except OSError:
        return ProviderData(CHATGPT)
    for path in files[:FILES_TO_TRY]:
        found = _last_rate_limits(path)
        if found is not None:
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = now
            return _build(found[0], found[1], mtime)
    return ProviderData(CHATGPT)
