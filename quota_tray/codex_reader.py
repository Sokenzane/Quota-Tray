"""Reads ChatGPT/Codex quota from Codex's local session files.

Only the end of the newest session files is read, and only the quota fields are used.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import List, Optional, Tuple

from .model import CHATGPT, ProviderData, Window
from .util import is_number, to_epoch

TAIL_BYTES = 512 * 1024
FIVE_HOUR_MAX_MINUTES = 360
RECENT_DAYS = 3
WIDE_SEARCH_FILES = 30

Found = Tuple[dict, Optional[float], float]  # rate_limits, event time, file modification time


def _find_key(obj: object, key: str, depth: int = 0) -> Optional[dict]:
    """First dict stored under `key` in nested JSON (a few levels deep at most)."""
    if depth > 5:
        return None
    children = []
    if isinstance(obj, dict):
        if isinstance(obj.get(key), dict):
            return obj[key]
        children = list(obj.values())
    elif isinstance(obj, list):
        children = obj
    for child in children:
        found = _find_key(child, key, depth + 1)
        if found:
            return found
    return None


def _tail_lines(path: Path) -> List[bytes]:
    with open(path, "rb") as handle:
        handle.seek(0, 2)
        start = max(0, handle.tell() - TAIL_BYTES)
        handle.seek(start)
        lines = handle.read().split(b"\n")
    return lines[1:] if start > 0 else lines  # the first line is probably cut


def _last_rate_limits(path: Path) -> Optional[Tuple[dict, Optional[float]]]:
    try:
        lines = _tail_lines(path)
    except OSError:
        return None
    for raw in reversed(lines):
        if b'"rate_limits"' not in raw:
            continue
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        limits = _find_key(event, "rate_limits")
        if limits:
            return limits, to_epoch(event.get("timestamp")) if isinstance(event, dict) else None
    return None


def _build(limits: dict, stamp: Optional[float], fallback_time: float) -> ProviderData:
    five: Optional[Window] = None
    seven: Optional[Window] = None
    for key in ("primary", "secondary"):
        raw = limits.get(key)
        if not isinstance(raw, dict) or not is_number(raw.get("used_percent")):
            continue
        window = Window(float(raw["used_percent"]), to_epoch(raw.get("resets_at")))
        minutes = raw.get("window_minutes")
        is_five = minutes <= FIVE_HOUR_MAX_MINUTES if is_number(minutes) else key == "primary"
        if is_five:
            five = five or window
        else:
            seven = seven or window
    return ProviderData(CHATGPT, five, seven, stamp if stamp is not None else fallback_time)


def _recent_files(root: Path) -> List[Path]:
    """Session files of the most recent days, newest first."""
    if not root.is_dir():
        return []
    day_dirs = sorted((p for p in root.glob("*/*/*") if p.is_dir()), reverse=True)[:RECENT_DAYS]
    files = [f for day in day_dirs for f in day.glob("rollout-*.jsonl")]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)


def _scan(files: List[Path]) -> Optional[Found]:
    for path in files:
        result = _last_rate_limits(path)
        if result is not None:
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = time.time()
            return result[0], result[1], mtime
    return None


def read_codex(sessions_dir: Path) -> ProviderData:
    """Latest known ChatGPT quota, or an empty ProviderData."""
    try:
        found = _scan(_recent_files(sessions_dir))
        if found is None and sessions_dir.is_dir():
            newest = sorted(sessions_dir.rglob("rollout-*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True)
            found = _scan(newest[:WIDE_SEARCH_FILES])
    except OSError:
        return ProviderData(CHATGPT)
    return ProviderData(CHATGPT) if found is None else _build(*found)
