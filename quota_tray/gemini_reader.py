"""Reads Gemini quota through the official Antigravity CLI (`agy usage --json`).

Quota-Tray never reads Google credentials: it runs Google's own command, which uses the
session `agy` already has and prints the quota. That command contacts Google's servers.
It is run at most every two minutes, and only from version 1.5.22, the first one with a
`usage` command (older versions could take the word "usage" as a prompt and spend quota):
the version is checked just before each run.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from .model import GEMINI, ProviderData, Window
from .util import Command, is_number, to_epoch

MIN_VERSION = (1, 5, 22)
MIN_INTERVAL_SECONDS = 120
TIMEOUT_SECONDS = 15

Runner = Callable[[List[str]], Optional[str]]


def find_cli() -> Optional[str]:
    """Path of `agy`, from PATH or its default install folder."""
    found = shutil.which("agy")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA")
    if local:
        default = Path(local) / "agy" / "bin" / "agy.exe"
        if default.is_file():
            return str(default)
    return None


_running: "set[Command]" = set()  # CLI processes started and not finished yet
_running_lock = threading.Lock()
_stopping = False  # set when the app quits: no new CLI is started after that


def run_cli(command: List[str]) -> Optional[str]:
    """Runs a command without a window and returns its output, or None if it failed.

    Stopped (with anything it started) after TIMEOUT_SECONDS, or by stop_running() when the app quits."""
    with _running_lock:  # started and registered in one step, so stop_running() never misses it
        if _stopping:
            return None
        try:
            process = Command(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, cwd=str(Path.home()))
        except (OSError, subprocess.SubprocessError):
            return None
        _running.add(process)
    try:
        output = process.output(TIMEOUT_SECONDS)
    finally:
        with _running_lock:
            _running.discard(process)
    return None if _stopping else output


def stop_running() -> None:
    """Stops any CLI still running and prevents new ones (called when the app quits)."""
    global _stopping
    with _running_lock:
        _stopping = True
        processes = list(_running)
    for process in processes:
        process.stop()


def parse_version(text: Optional[str]) -> Optional[Tuple[int, int, int]]:
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(part) for part in match.groups()) if match else None  # type: ignore[return-value]


def parse_usage(data: object, now: float) -> Tuple[Optional[Window], Optional[Window]]:
    """(5-hour, weekly) Gemini windows from the JSON printed by `agy usage --json`."""
    try:
        if data.get("status") != "SUCCESS" or data["command"].get("name") != "usage":  # type: ignore[union-attr]
            return None, None
        groups = data["command"]["data"]["groups"]  # type: ignore[index]
    except (AttributeError, KeyError, TypeError):
        return None, None
    five = seven = None
    for group in groups if isinstance(groups, list) else []:
        buckets = group.get("buckets") if isinstance(group, dict) else None
        for bucket in buckets if isinstance(buckets, list) else []:
            if not isinstance(bucket, dict) or bucket.get("disabled") is True:
                continue
            bucket_id = str(bucket.get("id", "")).lower()
            fraction = bucket.get("remaining_fraction")
            if bucket_id not in ("gemini-5h", "gemini-weekly") or not is_number(fraction) or not 0 <= fraction <= 1:
                continue
            reset = to_epoch(bucket.get("reset_time"))
            if reset is not None and reset <= now:
                continue  # an old reading: the window has been renewed since
            window = Window((1 - float(fraction)) * 100, reset)
            if bucket_id == "gemini-5h":
                five = window
            else:
                seven = window
    return five, seven


class GeminiReader:
    """Callable reader that returns the last result at once and refreshes it now and then.

    With `background` (the app's default) the CLI runs in a worker thread, so a slow `agy`
    never holds up the icon or the other providers. Tests run it inline.
    """

    def __init__(self, runner: Runner = run_cli, finder: Callable[[], Optional[str]] = find_cli,
                 clock: Callable[[], float] = time.time, background: bool = False) -> None:
        self._runner = runner
        self._finder = finder
        self._clock = clock
        self._background = background
        self._last_run: Optional[float] = None
        self._data = ProviderData(GEMINI, available=False)
        self._lock = threading.Lock()
        self._worker: Optional[threading.Thread] = None

    def __call__(self) -> ProviderData:
        now = self._clock()
        with self._lock:
            due = self._last_run is None or now - self._last_run >= MIN_INTERVAL_SECONDS
            busy = self._worker is not None and self._worker.is_alive()
            if due and not busy:
                self._last_run = now
                if self._background:
                    self._worker = threading.Thread(target=self._refresh, args=(now,), daemon=True)
                    self._worker.start()
                else:
                    self._refresh(now)
            return self._data

    def _refresh(self, now: float) -> None:
        try:
            data = self._read(now)
        except Exception:  # a broken CLI answer must never stop the app
            data = self._keep_previous()
        self._data = data

    def _read(self, now: float) -> ProviderData:
        cli = self._finder()
        if cli is None:
            return ProviderData(GEMINI, available=False)
        # The version is checked right before every `usage` call: a file replaced by an older
        # one (even with the same size and date) can never receive the word "usage" as a prompt.
        version = parse_version(self._runner([cli, "--version"]))
        if version is None or version < MIN_VERSION:
            return ProviderData(GEMINI)  # installed, but too old (or not answering) to report its quota
        output = self._runner([cli, "usage", "--json"])
        if output is None:
            return self._keep_previous()
        import json

        try:
            five, seven = parse_usage(json.loads(output), now)
        except ValueError:
            return self._keep_previous()
        if five is None and seven is None:
            return self._keep_previous()
        return ProviderData(GEMINI, five, seven, now)

    def _keep_previous(self) -> ProviderData:
        """A failed run keeps the last good reading (it shows its age) instead of blanking it."""
        return self._data if self._data.has_data() else ProviderData(GEMINI)
