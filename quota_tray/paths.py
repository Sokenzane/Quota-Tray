"""File locations (can be overridden with environment variables)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List


def data_dir() -> Path:
    """Folder for the app's own files (settings, Claude data, optional logos)."""
    override = os.environ.get("QUOTA_TRAY_DATA_DIR")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "QuotaTray" if base else Path.home() / ".quota-tray"


def claude_file() -> Path:
    return data_dir() / "claude.json"


def chain_file() -> Path:
    return data_dir() / "chain.txt"


def config_file() -> Path:
    return data_dir() / "config.json"


def error_log() -> Path:
    return data_dir() / "error.log"


def codex_sessions_dir() -> Path:
    override = os.environ.get("QUOTA_TRAY_CODEX_DIR")
    return Path(override) if override else Path.home() / ".codex" / "sessions"


def claude_settings_file() -> Path:
    """Claude Code's settings.json (honours CLAUDE_CONFIG_DIR like Claude Code does)."""
    override = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(override) if override else Path.home() / ".claude") / "settings.json"


def logo_dirs() -> List[Path]:
    """Where optional logo images are looked for, in order."""
    from .launcher import app_dir

    return [data_dir() / "logos", app_dir() / "assets" / "logos"]
