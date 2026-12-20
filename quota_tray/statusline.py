"""Claude Code status line hook: saves the remaining quota for Quota-Tray.

Claude Code sends a JSON document on standard input, with `rate_limits.five_hour` and
`rate_limits.seven_day` (`used_percentage`, `resets_at`). This hook writes them to a small
file that the app reads, and prints a short line for Claude Code's status bar. If the user
already had a status line, its command is saved in `chain.txt` (`chain-<id>.txt` for a Claude
Code profile other than ~/.claude): it is run too and its output
is shown first.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Optional

from . import i18n, paths
from .config import Config
from .formatting import fmt_remaining, window_short
from .model import FIVE_HOUR, SEVEN_DAY, Window
from .util import Command, percent, to_epoch

CHAIN_TIMEOUT_SECONDS = 10
CHAIN_GUARD = "QUOTA_TRAY_IN_STATUSLINE"  # set while a chained command runs, to prevent loops


def _load_saved() -> dict:
    try:
        data = json.loads(paths.claude_file(paths.claude_profile()).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("profile") == (paths.claude_profile() or "default"):
            return data
        return {}
    except (OSError, ValueError):
        return {}


def _save(data: dict) -> None:
    """Atomic write, so the app never reads a half-written file."""
    target = paths.claude_file(paths.claude_profile())  # one file per Claude Code profile: never mixed
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=str(target.parent), suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(data, out)
        os.replace(temp, target)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def record(payload: object, now: Optional[float] = None) -> str:
    """Saves the quota found in `payload` and returns our part of the status line ("" if none)."""
    limits = payload.get("rate_limits") if isinstance(payload, dict) else None
    if not isinstance(limits, dict):
        return ""
    data = _load_saved()  # a window missing from this payload keeps its last known value
    stamp = time.time() if now is None else now
    changed = False
    parts = []
    for key in (FIVE_HOUR, SEVEN_DAY):
        window = limits.get(key)
        used = percent(window.get("used_percentage")) if isinstance(window, dict) else None
        if used is not None:
            data[key] = {"used_percentage": used, "resets_at": window.get("resets_at"),  # type: ignore[union-attr]
                         "measured_at": stamp}  # each window keeps the time of its own reading
            changed = True
        stored = data.get(key)
        stored_used = percent(stored.get("used_percentage")) if isinstance(stored, dict) else None
        if stored_used is not None:
            # Same rule as the icon: a window whose reset time has passed is full again.
            shown = Window(stored_used, to_epoch(stored.get("resets_at")))  # type: ignore[union-attr]
            parts.append(f"{window_short(key)} {fmt_remaining(shown, stamp)}")
    if changed:
        data["profile"] = paths.claude_profile() or "default"
        data["updated_at"] = stamp
        try:
            _save(data)
        except OSError:
            pass
    return i18n.t("statusline.left", parts=" · ".join(parts)) if parts else ""


def _run_chained(raw: bytes, profile: Optional[str] = None) -> str:
    """Output of the user's previous status line command, if one was chained.

    The command comes from the user's own Claude Code settings (saved in chain.txt when they
    chose to keep it) and receives exactly what Claude Code would have sent it.
    """
    if os.environ.get(CHAIN_GUARD):
        return ""  # we are already inside a chained call: never chain again
    if profile != paths.claude_profile():
        return ""  # a hook made for another Claude Code profile (or copied there): never forward its data
    from .statusline_setup import SettingsChanged, _ConnectLock, is_ours

    try:
        target = paths.chain_file(profile)
        if not target.is_file():
            return ""
        with _ConnectLock():  # never read across a change of hook and command
            try:
                paths.chain_pending(profile).stat()
            except FileNotFoundError:
                command = target.read_text(encoding="utf-8").strip()
            else:
                return ""  # interrupted installation
    except (SettingsChanged, OSError, UnicodeDecodeError):
        return ""
    if not command or is_ours(command):
        return ""
    env = dict(os.environ, **{CHAIN_GUARD: "1"})
    try:
        process = Command(command, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (process.output(CHAIN_TIMEOUT_SECONDS, raw) or "").strip()


def build_line(raw: bytes, profile: Optional[str] = None) -> str:
    """Full status line for the JSON received from Claude Code."""
    try:
        payload = json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        payload = {}
    return " | ".join(part for part in (_run_chained(raw, profile), record(payload)) if part)


def _read_stdin() -> bytes:
    # The packaged .exe has no console: stdin may be None, so fall back to the raw handle.
    try:
        stream = sys.stdin.buffer if sys.stdin is not None else open(0, "rb", closefd=False)
        return stream.read()
    except (OSError, ValueError, AttributeError):
        return b""


def _write_stdout(text: str) -> None:
    data = (text + "\n").encode("utf-8")
    try:
        if sys.stdout is not None:
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
        else:
            with open(1, "wb", closefd=False) as out:
                out.write(data)
    except (OSError, ValueError, AttributeError):
        pass


def main(language: Optional[str] = None, profile: Optional[str] = None) -> None:
    """Entry point of `--statusline`: JSON on stdin, status line on stdout. `profile` picks the
    command chained for that Claude Code profile."""
    i18n.set_language(language or Config.load().language)
    _write_stdout(build_line(_read_stdin(), profile))
