"""Reads Claude's quota from the file written by the Claude Code status line hook."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .model import CLAUDE, ProviderData, Window
from .util import is_number, to_epoch


def _window(raw: object) -> Optional[Window]:
    if not isinstance(raw, dict) or not is_number(raw.get("used_percentage")):
        return None
    return Window(float(raw["used_percentage"]), to_epoch(raw.get("resets_at")))


def read_claude(path: Path) -> ProviderData:
    """Latest Claude quota saved in `path`, or an empty ProviderData."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ProviderData(CLAUDE)
    if not isinstance(data, dict):
        return ProviderData(CLAUDE)
    return ProviderData(CLAUDE, _window(data.get("five_hour")), _window(data.get("seven_day")),
                        to_epoch(data.get("updated_at")))
