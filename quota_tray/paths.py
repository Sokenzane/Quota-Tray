"""File locations (can be overridden with environment variables)."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Optional


def data_dir() -> Path:
    """Folder for the app's own files (settings, Claude data)."""
    override = os.environ.get("QUOTA_TRAY_DATA_DIR")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "QuotaTray" if base else Path.home() / ".quota-tray"


def claude_file(profile: Optional[str] = None) -> Path:
    """Claude quota saved by the hook, one file per Claude Code profile (see claude_profile)."""
    return data_dir() / ("claude-%s.json" % profile if profile else "claude.json")


def cache_profile(path: Path) -> Optional[str]:
    if path.name == "claude.json":
        return "default"
    match = re.fullmatch(r"claude-([0-9a-f]{12})\.json", path.name)
    return match.group(1) if match else None


def claude_files() -> list:
    """Every saved Claude quota file (the default profile's and other profiles')."""
    folder = data_dir()
    return [folder / "claude.json", *sorted(p for p in folder.glob("claude-*.json") if cache_profile(p))]


def chain_file(profile: Optional[str] = None) -> Path:
    """The user's previous status line command, saved for one Claude Code profile
    (chain.txt for the default ~/.claude profile, chain-<id>.txt for another settings folder)."""
    return data_dir() / ("chain-%s.txt" % profile if profile else "chain.txt")


def chain_pending(profile: Optional[str]) -> Path:
    return chain_file(profile).with_suffix(".pending")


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


def claude_profile(settings: Optional[Path] = None) -> Optional[str]:
    """Short id of a Claude Code settings file other than the default one (None for ~/.claude),
    so each profile keeps its own chained command."""
    settings = settings or claude_settings_file()
    default = Path.home() / ".claude" / "settings.json"
    try:
        same = os.path.normcase(os.path.abspath(settings)) == os.path.normcase(os.path.abspath(default))
    except (OSError, ValueError):
        same = False
    if same:
        return None
    key = os.path.normcase(os.path.abspath(settings)).encode("utf-8", "replace")
    return hashlib.sha256(key).hexdigest()[:12]
