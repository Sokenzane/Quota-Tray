"""Connects the status line hook to Claude Code (the `statusLine` entry of its settings.json)."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from . import launcher, paths
from .i18n import t

FREE = "free"  # no status line yet (or an older Quota-Tray one to replace)
CONNECTED = "connected"  # already set to this app
OTHER = "other"  # the user has their own status line command
UNSUPPORTED = "unsupported"  # a status line that is not a command
INVALID = "invalid"  # settings.json is not valid JSON

BACKUP_NAME = "settings.json.bak-quota-tray"


@dataclass
class Plan:
    path: Path
    settings: dict
    existing: Optional[dict]
    ours: dict
    status: str


def is_ours(command: str) -> bool:
    """True for a status line command that runs Quota-Tray (this copy or an older one)."""
    lowered = command.lower().replace("\\", "/")
    if "--statusline" not in lowered:
        return False
    return "quotatray.exe" in lowered or ("quota" in lowered and "run.pyw" in lowered)


def _write_atomic(path: Path, text: str) -> None:
    """Writes the whole file or nothing: Claude Code never sees a half-written settings.json."""
    handle, temp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def inspect(path: Optional[Path] = None) -> Plan:
    """Reads Claude Code's settings and decides what connecting would do."""
    path = path or paths.claude_settings_file()
    ours = {"type": "command", "command": launcher.command_string("--statusline")}
    settings: dict = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return Plan(path, {}, None, ours, INVALID)
        if not isinstance(loaded, dict):
            return Plan(path, {}, None, ours, INVALID)
        settings = loaded
    existing = settings.get("statusLine")
    if not existing:
        return Plan(path, settings, None, ours, FREE)
    command = existing.get("command") if isinstance(existing, dict) else None
    if not isinstance(command, str) or existing.get("type") != "command":
        return Plan(path, settings, existing, ours, UNSUPPORTED)
    if command == ours["command"]:
        status = CONNECTED
    else:
        status = FREE if is_ours(command) else OTHER
    return Plan(path, settings, existing, ours, status)


def apply(plan: Plan, chain: bool = False) -> None:
    """Writes the status line (after a backup). `chain` keeps the user's own status line next to ours."""
    if plan.status == OTHER and not chain:
        raise ValueError("a status line already exists: chain it or leave it")
    if plan.status not in (FREE, OTHER):
        raise ValueError("nothing to apply for status " + plan.status)
    if plan.status == OTHER:
        paths.data_dir().mkdir(parents=True, exist_ok=True)
        paths.chain_file().write_text(plan.existing["command"], encoding="utf-8")  # type: ignore[index]
    backup = plan.path.with_name(BACKUP_NAME)
    if plan.path.exists() and not backup.exists():  # the first backup is the user's original: keep it
        shutil.copy2(plan.path, backup)
    settings = dict(plan.settings)
    settings["statusLine"] = plan.ours
    plan.path.parent.mkdir(parents=True, exist_ok=True)
    _write_atomic(plan.path, json.dumps(settings, indent=2, ensure_ascii=False) + "\n")


def connect(ask: Callable[[str], bool], tell: Callable[[str], None]) -> bool:
    """Interactive flow used by the tray menu. Returns True if the settings were changed."""
    plan = inspect()
    if plan.status == INVALID:
        tell(t("connect.invalid", path=plan.path))
    elif plan.status == CONNECTED:
        tell(t("connect.already"))
    elif plan.status == UNSUPPORTED:
        tell(t("connect.unsupported"))
    else:
        chain = plan.status == OTHER
        if not ask(t("connect.ask_chain" if chain else "connect.ask_new")):
            return False
        try:
            apply(plan, chain)
        except OSError:
            tell(t("connect.failed"))
            return False
        tell(t("connect.done"))
        return True
    return False


def run_cli(do_apply: bool, chain: bool) -> int:
    """`--install-statusline`: shows the plan, and applies it with --apply."""
    plan = inspect()
    print(t("setup.settings_file", path=plan.path))
    if plan.status == INVALID:
        print(t("connect.invalid", path=plan.path))
        return 1
    print(t("setup.wanted"))
    print(json.dumps(plan.ours, indent=2, ensure_ascii=False))
    if plan.existing:
        print(t("setup.existing"))
        print(json.dumps(plan.existing, indent=2, ensure_ascii=False))
    if plan.status == CONNECTED:
        print(t("connect.already"))
        return 0
    if plan.status == UNSUPPORTED:
        print(t("connect.unsupported"))
        return 1
    if not do_apply:
        print(t("setup.dry_run"))
        return 0
    if plan.status == OTHER and not chain:
        print(t("setup.exists_no_chain"))
        return 1
    apply(plan, chain)
    print(t("setup.done"))
    return 0
