"""Reads Claude's quota from the file written by the Claude Code status line hook."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

from .paths import cache_profile
from .model import CLAUDE, ProviderData, Window
from .util import percent, to_epoch


def _window(raw: object) -> Optional[Window]:
    used = percent(raw.get("used_percentage")) if isinstance(raw, dict) else None
    if used is None:
        return None
    return Window(used, to_epoch(raw.get("resets_at")), to_epoch(raw.get("measured_at")))


def read_claude(path: Path) -> ProviderData:
    """Latest Claude quota saved in `path`, or an empty ProviderData."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ProviderData(CLAUDE)
    if not isinstance(data, dict):
        return ProviderData(CLAUDE)
    profile = cache_profile(path)
    if profile and data.get("profile") != profile:
        return ProviderData(CLAUDE)  # legacy shared cache or copied from another profile
    return ProviderData(CLAUDE, _window(data.get("five_hour")), _window(data.get("seven_day")),
                        to_epoch(data.get("updated_at")), profile=profile)


def read_newest(paths: Iterable[Path]) -> ProviderData:
    """The most recently updated of several saved files (one per Claude Code profile): the
    figures of two accounts are never mixed."""
    best = ProviderData(CLAUDE)
    for path in paths:
        if not cache_profile(path):
            continue
        data = read_claude(path)
        if data.has_data() and (best.updated_at or 0) <= (data.updated_at or 0):
            best = data
    return best
