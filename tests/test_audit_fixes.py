"""One test (or more) per finding of the v1.1.0 audit, so none of them can come back."""
import json
import os
import time

import pytest

from quota_tray import paths, statusline, statusline_setup
from quota_tray.model import FIVE_HOUR, ProviderData, Window

NOW = 1797700000.0


# ----- B1: the demo never touches real files -----

def test_demo_runs_in_its_own_throw_away_folder(monkeypatch):
    from quota_tray import cli

    monkeypatch.setenv("QUOTA_TRAY_DATA_DIR", "/real/settings")
    folder = cli._isolate_demo()
    try:
        assert os.environ["QUOTA_TRAY_DATA_DIR"] == folder != "/real/settings"
        assert paths.config_file().parent == paths.data_dir()
        assert str(paths.data_dir()) == folder
    finally:
        os.rmdir(folder)


def test_demo_cannot_be_mixed_with_other_modes():
    from quota_tray.cli import main

    for other in (["--statusline"], ["--install-statusline"], ["--check-assets"], ["--test-sound", "low"]):
        with pytest.raises(SystemExit):
            main(["--demo", *other])


def test_demo_menu_does_not_change_windows_startup_or_claude_code(monkeypatch):
    from quota_tray import autostart
    from quota_tray.app import TrayApp

    app = TrayApp(demo=True)
    app._toggle_autostart(None, None)
    app._connect_claude(None, None)
    assert not autostart.is_enabled()
    assert not paths.claude_settings_file().exists()


# ----- B2: one copy at a time, for the whole run -----

def test_the_instance_lock_is_held_until_released():
    from quota_tray.instance import SingleInstance

    first, second = SingleInstance(), SingleInstance()
    assert first.acquire()
    assert not second.acquire()
    first.release()
    assert second.acquire()
    second.release()


# ----- B3 / B4: Claude Code settings -----

def _write_settings(data):
    path = paths.claude_settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_reconnecting_without_chaining_removes_an_old_chained_command():
    _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    statusline_setup.apply(statusline_setup.inspect(), chain=True)
    assert paths.chain_file(paths.claude_profile()).exists()
    _write_settings({})  # the user removed the status line by hand
    statusline_setup.apply(statusline_setup.inspect())
    assert not paths.chain_file(paths.claude_profile()).exists()


def test_a_failed_write_puts_the_chain_back(monkeypatch):
    paths.data_dir().mkdir(parents=True)
    paths.chain_file(paths.claude_profile()).write_text("old-bar", encoding="utf-8")
    _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    plan = statusline_setup.inspect()

    real_put = statusline_setup._install

    def broken(source, target, backup):
        if target.name == "settings.json" and str(source).endswith(".tmp"):
            raise OSError("disk full")
        real_put(source, target, backup)

    monkeypatch.setattr(statusline_setup, "_install", broken)
    with pytest.raises(OSError):
        statusline_setup.apply(plan, chain=True)
    assert paths.chain_file(paths.claude_profile()).read_text(encoding="utf-8") == "old-bar"


def test_settings_changed_during_the_dialog_are_never_overwritten():
    path = _write_settings({"theme": "dark"})
    plan = statusline_setup.inspect()
    path.write_text(json.dumps({"theme": "dark", "model": "new"}), encoding="utf-8")  # changed meanwhile
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    assert json.loads(path.read_text(encoding="utf-8")) == {"theme": "dark", "model": "new"}


def test_connect_reports_a_change_and_ignores_a_second_click():
    path = _write_settings({"theme": "dark"})
    messages = []

    def ask(_text):
        path.write_text(json.dumps({"theme": "light"}), encoding="utf-8")  # edited while asking
        return True

    assert statusline_setup.connect(ask, messages.append) is False
    assert "changed" in messages[-1]
    with statusline_setup._connecting:  # a dialog is already open
        assert statusline_setup.connect(lambda _t: True, messages.append) is False


def test_an_existing_backup_is_kept_even_when_created_meanwhile():
    path = _write_settings({"theme": "original"})
    path.with_name(statusline_setup.BACKUP_NAME).write_text("earlier backup", encoding="utf-8")
    statusline_setup.apply(statusline_setup.inspect())
    assert path.with_name(statusline_setup.BACKUP_NAME).read_text(encoding="utf-8") == "earlier backup"


# ----- I2 / I3: Gemini -----

class Cli:
    def __init__(self, version="agy 1.5.30"):
        self.version = version
        self.calls = []

    def __call__(self, command):
        self.calls.append(command[1:])
        if command[1:] == ["--version"]:
            return self.version
        return json.dumps({"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [
            {"buckets": [{"id": "gemini-5h", "remaining_fraction": 0.5, "reset_time": "2096-01-01T00:00:00Z"}]}]}}})


def test_a_failed_version_check_is_tried_again(tmp_path):
    from quota_tray.gemini_reader import GeminiReader

    cli, clock = Cli(version=None), {"now": NOW}
    reader = GeminiReader(runner=cli, finder=lambda: str(tmp_path / "agy.exe"), clock=lambda: clock["now"])
    assert not reader().has_data()
    cli.version = "agy 1.5.30"
    clock["now"] += 121
    assert reader().has_data()


def test_a_replaced_cli_is_checked_again(tmp_path):
    from quota_tray.gemini_reader import GeminiReader

    exe = tmp_path / "agy.exe"
    exe.write_text("v1")
    cli, clock = Cli(), {"now": NOW}
    reader = GeminiReader(runner=cli, finder=lambda: str(exe), clock=lambda: clock["now"])
    assert reader().has_data()
    exe.write_text("v0")  # same size (and maybe the same date): still checked again
    cli.version = "agy 1.5.10"
    clock["now"] += 121
    data = reader()
    assert not data.has_data() and cli.calls.count(["--version"]) == 2


def test_a_running_cli_is_stopped_when_the_app_quits():
    import sys
    import threading

    from quota_tray import gemini_reader

    result = {}
    worker = threading.Thread(target=lambda: result.setdefault(
        "out", gemini_reader.run_cli([sys.executable, "-c", "import time; time.sleep(30)"])))
    worker.start()
    for _ in range(100):
        if gemini_reader._running:
            break
        threading.Event().wait(0.05)
    gemini_reader.stop_running()
    worker.join(timeout=5)
    assert not worker.is_alive() and result["out"] is None and not gemini_reader._running
    assert gemini_reader.run_cli([sys.executable, "-c", "print(1)"]) is None  # nothing new after quitting
    gemini_reader._stopping = False


def test_null_buckets_and_a_crashing_cli_are_survived():
    from quota_tray.gemini_reader import GeminiReader, parse_usage

    doc = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [{"buckets": None}, None]}}}
    assert parse_usage(doc, NOW) == (None, None)

    def explode(_command):
        raise RuntimeError("boom")

    data = GeminiReader(runner=explode, finder=lambda: "agy")()
    assert data.name == "Gemini" and not data.has_data()  # no crash, just no data


def test_background_mode_answers_at_once():
    import threading

    from quota_tray.gemini_reader import GeminiReader

    started, release = threading.Event(), threading.Event()

    def slow(command):
        started.set()
        release.wait(5)
        return "agy 1.5.30" if command[1:] == ["--version"] else None

    reader = GeminiReader(runner=slow, finder=lambda: "agy", background=True)
    begin = time.time()
    reader()
    assert time.time() - begin < 1  # did not wait for the CLI
    assert started.wait(2)
    release.set()


def test_one_failing_source_does_not_stop_the_others():
    from quota_tray.monitor import Monitor

    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] > 1:
            raise ValueError("bad data")
        return ProviderData("Gemini", Window(10, NOW + 3600), None, NOW)

    monitor = Monitor([lambda: ProviderData("Claude", Window(20, NOW + 3600)), flaky])
    first, _ = monitor.poll(NOW)
    second, _ = monitor.poll(NOW + 20)
    assert second.get("claude").has_data()
    assert second.get("gemini") == first.get("gemini")  # previous reading kept


# ----- I4: history -----

def test_history_survives_invalid_bytes_and_bad_entries(tmp_path):
    from quota_tray.history import History

    path = tmp_path / "h.jsonl"
    path.write_bytes(b'\xff\xfe junk\n{"t": 1797700000, "k": "claude", "v": 80}\n'
                     b'{"t": 1797700000, "k": "../evil", "v": 50}\n{"t": 1797700000, "k": "claude", "v": 900}\n')
    history = History(path)
    history.load(now=NOW + 60)
    assert history.series("claude", 0) == [(NOW, 80.0)]
    assert history.series("../evil", 0) == []


def test_an_unreadable_history_is_left_alone(tmp_path):
    from quota_tray.history import History

    folder = tmp_path / "h.jsonl"
    folder.mkdir()  # reading fails (not a file)
    (folder / "keep").write_text("x")
    History(folder).load(now=NOW)
    assert (folder / "keep").exists()


def test_clearing_stops_recording(tmp_path):
    from quota_tray.history import History

    path = tmp_path / "h.jsonl"
    history = History(path)
    assert history.clear()
    history.record([ProviderData("Claude", Window(30, NOW + 3600), None, NOW)], NOW)
    assert not path.exists()


# ----- I5: dates -----

def test_dates_in_milliseconds_and_absurd_dates():
    from quota_tray.formatting import fmt_clock
    from quota_tray.util import to_epoch

    assert to_epoch(1797700000000) == 1797700000.0
    assert to_epoch(float("inf")) is None and to_epoch(float("nan")) is None
    assert to_epoch(12) is None and to_epoch(10 ** 30) is None
    assert to_epoch("9999-12-31T23:59:59Z") is None
    assert fmt_clock(1e20, NOW) == "?"


# ----- I6: resets -----

def test_a_reset_replaced_before_the_next_poll_is_still_announced():
    from quota_tray.monitor import Monitor

    reset = {"at": NOW + 10}
    monitor = Monitor([lambda: ProviderData("Claude", Window(30, reset["at"]), None, NOW)])
    monitor.poll(NOW + 9)
    reset["at"] = NOW + 5 * 3600  # by the next poll, the window has already been renewed
    events = monitor.poll(NOW + 11)[1]
    assert [(e.kind, e.window, e.resets_at) for e in events] == [("reset", FIVE_HOUR, NOW + 10)]
    assert monitor.poll(NOW + 31)[1] == []


# ----- I7: Codex sessions -----

def _event(used, stamp="2026-12-19T10:00:00Z", nested=False):
    limits = {"primary": {"used_percent": used, "window_minutes": 300, "resets_at": 4000000000}}
    payload = {"type": "token_count", "rate_limits": limits}
    if nested:
        payload = {"type": "tool_output", "data": {"rate_limits": limits}}
    return json.dumps({"timestamp": stamp, "type": "event_msg", "payload": payload})


def test_a_long_session_in_an_older_folder_is_found(tmp_path):
    from quota_tray.codex_reader import read_codex

    root = tmp_path / "sessions"
    for day, used, stamp in (("10", 77.0, 2_000), ("17", 10.0, 1_000), ("18", 11.0, 1_100),
                             ("19", 12.0, 1_200)):
        folder = root / "2026" / "12" / day
        folder.mkdir(parents=True)
        file = folder / f"rollout-{day}.jsonl"
        file.write_text(_event(used) + "\n", encoding="utf-8")
        os.utime(file, (NOW + stamp, NOW + stamp))
    assert read_codex(root, now=NOW).five_hour.used_percent == 77.0  # still being written to


def test_a_quota_far_back_and_an_exact_line_boundary(tmp_path):
    from quota_tray import codex_reader

    root = tmp_path / "sessions" / "2026" / "12" / "19"
    root.mkdir(parents=True)
    file = root / "rollout-x.jsonl"
    filler = json.dumps({"type": "event_msg", "payload": {"type": "agent_message", "message": "x" * 1000}})
    file.write_text(_event(42.0) + "\n" + (filler + "\n") * 700, encoding="utf-8")  # quota ~700 KB back
    assert codex_reader.read_codex(tmp_path / "sessions", now=NOW).five_hour.used_percent == 42.0

    for newline in (b"\n", b"\r\n"):
        exact = tmp_path / "exact.jsonl"
        last = _event(55.0).encode("utf-8") + newline
        exact.write_bytes(_event(1.0).encode("utf-8") + newline + last)  # bytes: same on every OS
        lines = codex_reader._tail_lines(exact, len(last))
        assert lines[0].startswith(b"{") and b"55.0" in lines[0]  # block starts exactly on a line


def test_quota_found_only_in_codex_own_events(tmp_path):
    from quota_tray.codex_reader import read_codex

    root = tmp_path / "sessions" / "2026" / "12" / "19"
    root.mkdir(parents=True)
    (root / "rollout-x.jsonl").write_text(_event(20.0) + "\n" + _event(99.0, nested=True) + "\n", encoding="utf-8")
    assert read_codex(tmp_path / "sessions", now=NOW).five_hour.used_percent == 20.0


def _raw(payload):
    return json.dumps({"timestamp": "2026-12-19T10:00:00Z", "type": "event_msg", "payload": payload})


def test_only_the_general_quota_of_token_count_events_is_used(tmp_path):
    from quota_tray.codex_reader import read_codex

    root = tmp_path / "sessions" / "2026" / "12" / "19"
    root.mkdir(parents=True)
    window = {"used_percent": 97.0, "window_minutes": 300, "resets_at": 4000000000}
    noise = [
        _raw({"type": "token_count", "rate_limits": {"limit_id": "codex_other", "primary": window}}),
        _raw({"type": "tool_output", "rate_limits": {"primary": window}}),
        _raw({"type": "token_count", "rate_limits": {"primary": None, "secondary": None}}),
    ]
    lines = [_event(20.0)] + noise
    (root / "rollout-x.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert read_codex(tmp_path / "sessions", now=NOW).five_hour.used_percent == 20.0


def test_many_recent_files_without_quota_and_a_refresh(tmp_path):
    from quota_tray import codex_reader

    root = tmp_path / "sessions" / "2026" / "12" / "19"
    root.mkdir(parents=True)
    good = root / "rollout-good.jsonl"
    good.write_text(_event(33.0) + "\n", encoding="utf-8")
    os.utime(good, (NOW, NOW))
    for n in range(6):
        empty = root / f"rollout-{n}.jsonl"
        empty.write_text("{}\n", encoding="utf-8")
        os.utime(empty, (NOW + 10 + n, NOW + 10 + n))
    assert codex_reader.read_codex(tmp_path / "sessions", now=NOW).five_hour.used_percent == 33.0

    newer = root / "rollout-new.jsonl"
    newer.write_text(_event(44.0) + "\n", encoding="utf-8")
    os.utime(newer, (NOW + 100, NOW + 100))
    codex_reader.forget_listing()  # a refresh from the menu sees the new session at once
    assert codex_reader.read_codex(tmp_path / "sessions", now=NOW + 1).five_hour.used_percent == 44.0


# ----- I8: the icon loop -----

def test_a_failed_drawing_is_retried(monkeypatch):
    from quota_tray import app as appmod
    from quota_tray.app import TrayApp

    app = TrayApp(demo=True)
    app._poll = lambda now: None
    real = appmod.render_icon
    state = {"fail": True}

    def flaky(*args, **kwargs):
        if state.pop("fail", False):
            raise RuntimeError("GDI hiccup")
        return real(*args, **kwargs)

    monkeypatch.setattr(appmod, "render_icon", flaky)
    with pytest.raises(RuntimeError):
        app._new_image(NOW)
    assert app._new_image(NOW) is not None  # not skipped as "already drawn"


# ----- M2: settings file -----

def test_settings_are_cleaned_and_saved_atomically():
    from quota_tray.config import Config

    paths.data_dir().mkdir(parents=True)
    paths.config_file().write_text('{"order": ["claude", "claude", "gemini"], "history": "false"}', encoding="utf-8")
    loaded = Config.load()
    assert loaded.order == ["claude", "gemini"] and loaded.history is True
    loaded.save()
    assert sorted(p.name for p in paths.data_dir().iterdir()) == ["config.json"]


# ----- M3: status line -----

def test_status_line_shows_a_passed_reset_as_full():
    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 90, "resets_at": NOW - 10}}}, now=NOW)
    line = statusline.record({"rate_limits": {"seven_day": {"used_percentage": 10, "resets_at": 4000000000}}}, now=NOW)
    assert line.startswith("Left 5h ~100%")  # assumed after the reset, not measured


def test_an_unreadable_chain_file_is_ignored():
    paths.data_dir().mkdir(parents=True)
    profile = paths.claude_profile()
    paths.chain_file(profile).write_bytes(b"\xff\xfe\x00bad")
    assert statusline._run_chained(b"{}", profile) == ""


# ----- M4: Windows startup -----

def test_no_startup_folder_means_no_relative_path(monkeypatch):
    from quota_tray import autostart

    monkeypatch.delenv("APPDATA", raising=False)
    assert autostart.startup_dir() is None and not autostart.is_enabled()
    with pytest.raises(OSError):
        autostart.enable()
    autostart.disable()  # nothing to do, no error


# ----- D2: bounded resources -----

def test_old_alerts_are_forgotten():
    from quota_tray.monitor import FORGET_AFTER_SECONDS, Monitor

    reset = {"at": NOW + 10}
    monitor = Monitor([lambda: ProviderData("Claude", Window(95, reset["at"]))])
    monitor.poll(NOW)
    assert monitor._fired
    reset["at"] = NOW + FORGET_AFTER_SECONDS * 3
    monitor.poll(NOW + FORGET_AFTER_SECONDS * 2)
    assert all(item[3] > NOW + FORGET_AFTER_SECONDS for item in monitor._fired)


# ----- Second review -----

def test_demo_is_isolated_before_any_setting_is_read(monkeypatch, tmp_path):
    from quota_tray import cli, config

    real = tmp_path / "real"
    monkeypatch.setenv("QUOTA_TRAY_DATA_DIR", str(real))
    seen = []
    original = config.Config.load

    def spy(*args, **kwargs):
        seen.append(paths.data_dir())
        return original(*args, **kwargs)

    monkeypatch.setattr(config.Config, "load", staticmethod(spy))
    monkeypatch.setattr(cli, "_run_tray", lambda demo: 0)
    assert cli.main(["--demo"]) == 0
    assert seen and all(folder != real for folder in seen)
    assert not real.exists()


def test_an_unusable_settings_folder_does_not_crash_the_lock(monkeypatch, tmp_path):
    from quota_tray.instance import SingleInstance

    blocker = tmp_path / "file"
    blocker.write_text("x")
    monkeypatch.setenv("QUOTA_TRAY_DATA_DIR", str(blocker))  # a file where the folder should be
    first, second = SingleInstance(), SingleInstance()
    assert first.acquire()
    if os.name == "nt":
        assert not second.acquire()  # the named system lock still allows only one copy
    first.release()
    assert second.acquire()
    second.release()


def test_each_claude_profile_keeps_its_own_chained_command(monkeypatch, tmp_path):
    profile_a, profile_b = tmp_path / "a", tmp_path / "b"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(profile_a))
    _write_settings({})
    statusline_setup.apply(statusline_setup.inspect())  # A: no chaining
    hook_a = json.loads(paths.claude_settings_file().read_text(encoding="utf-8"))["statusLine"]["command"]

    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(profile_b))
    _write_settings({"statusLine": {"type": "command", "command": "b-bar"}})
    statusline_setup.apply(statusline_setup.inspect(), chain=True)  # B: chained
    hook_b = json.loads(paths.claude_settings_file().read_text(encoding="utf-8"))["statusLine"]["command"]

    assert hook_a != hook_b
    profile = statusline_setup.command_profile(hook_a)
    assert profile and not paths.chain_file(profile).exists()  # A never runs B's command
    assert paths.chain_file(statusline_setup.command_profile(hook_b)).read_text(encoding="utf-8") == "b-bar"


def test_a_change_of_a_single_byte_is_detected():
    path = paths.claude_settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"flag": true}', encoding="utf-8")
    plan = statusline_setup.inspect()
    path.write_text('{"flag": 1}', encoding="utf-8")  # equal for Python, but not the same file
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    assert path.read_text(encoding="utf-8") == '{"flag": 1}'


def test_a_change_during_the_backup_is_never_overwritten(monkeypatch):
    path = _write_settings({"theme": "dark"})
    plan = statusline_setup.inspect()
    real_backup = statusline_setup._backup_once

    def backup_then_edit(target, raw):
        real_backup(target, raw)
        path.write_text(json.dumps({"theme": "edited"}), encoding="utf-8")

    monkeypatch.setattr(statusline_setup, "_backup_once", backup_then_edit)
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    assert json.loads(path.read_text(encoding="utf-8")) == {"theme": "edited"}


def test_an_interrupted_backup_leaves_no_partial_file(monkeypatch):
    path = _write_settings({"theme": "dark"})
    real_fsync = os.fsync

    def broken(_fd):
        raise OSError("disk full")

    monkeypatch.setattr(os, "fsync", broken)
    with pytest.raises(OSError):
        statusline_setup.apply(statusline_setup.inspect())
    monkeypatch.setattr(os, "fsync", real_fsync)
    assert sorted(p.name for p in path.parent.iterdir()) == ["settings.json"]  # no backup, no temp file
    statusline_setup.apply(statusline_setup.inspect())  # the next try makes a complete one
    backup = path.with_name(statusline_setup.BACKUP_NAME)
    assert json.loads(backup.read_text(encoding="utf-8")) == {"theme": "dark"}


def test_replacing_an_older_hook_asks_before_dropping_its_chained_command():
    profile = paths.claude_profile()
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    old_hook = '"C:/old/QuotaTray.exe" --statusline' + (" --profile " + profile if profile else "")
    paths.chain_file(profile).write_text("my-bar", encoding="utf-8")
    _write_settings({"statusLine": {"type": "command", "command": old_hook}})
    questions = []

    def ask(text):
        questions.append(text)
        return True

    assert statusline_setup.connect(ask, lambda _t: None)
    assert len(questions) == 2 and "my-bar" in questions[1]
    assert paths.chain_file(profile).read_text(encoding="utf-8") == "my-bar"


def test_history_is_never_wiped_after_a_failed_read(tmp_path, monkeypatch):
    from pathlib import Path

    from quota_tray.history import History, PRUNE_EVERY_SECONDS

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps({"t": NOW - 60, "k": "claude", "v": 50}) + "\n", encoding="utf-8")
    real_read = Path.read_bytes
    failing = {"on": True}

    def read_bytes(self):
        if failing["on"] and self == path:
            raise PermissionError("locked")
        return real_read(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    store = History(path)
    store.load(now=NOW)
    store.record([], NOW + PRUNE_EVERY_SECONDS + 1)  # still unreadable: the file is not rewritten
    assert "claude" in path.read_text(encoding="utf-8")
    failing["on"] = False
    store.record([], NOW + 2 * PRUNE_EVERY_SECONDS + 2)  # readable again: the old points come back
    assert store.series("claude", 0) == [(NOW - 60, 50.0)]


def test_an_enormous_number_is_refused_not_raised(tmp_path):
    from quota_tray.history import History
    from quota_tray.util import to_epoch

    assert to_epoch(10 ** 400) is None
    path = tmp_path / "history.jsonl"
    path.write_text('{"t": ' + "9" * 400 + ', "k": "claude", "v": 5}\n'
                    + json.dumps({"t": NOW, "k": "claude", "v": 7}) + "\n", encoding="utf-8")
    store = History(path)
    store.load(now=NOW + 1)
    assert store.series("claude", 0) == [(NOW, 7.0)]


def test_a_reset_is_announced_even_if_its_window_is_missing_for_a_poll():
    from quota_tray.monitor import Monitor

    state = {"window": Window(30, NOW + 10)}
    monitor = Monitor([lambda: ProviderData("Claude", state["window"], None, NOW)])
    monitor.poll(NOW + 9)
    state["window"] = None  # the source answered without this window
    first = monitor.poll(NOW + 11)[1]
    state["window"] = Window(0, NOW + 30)
    later = monitor.poll(NOW + 12)[1]
    events = [(e.kind, e.resets_at) for e in first + later]
    assert events == [("reset", NOW + 10)]


# ----- Third review -----

def _counting_command(tmp_path, name):
    script = tmp_path / f"{name}.py"
    script.write_text(f"import sys; data = sys.stdin.buffer.read(); print('{name}', len(data))", encoding="utf-8")
    import sys
    return f'"{sys.executable}" "{script}"'


def test_an_old_hook_without_profile_never_forwards_another_profile_s_data(tmp_path, monkeypatch):
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    paths.chain_file(None).write_text(_counting_command(tmp_path, "default"), encoding="utf-8")
    raw = json.dumps({"session": "x"}).encode()
    assert paths.claude_profile() is not None  # the tests run in a custom profile
    assert statusline.build_line(raw, None) == ""  # an old hook (no --profile) in this profile: nothing chained
    other = "0123456789ab"
    paths.chain_file(other).write_text(_counting_command(tmp_path, "other"), encoding="utf-8")
    assert statusline.build_line(raw, other) == ""  # a hook copied from another profile: nothing chained
    mine = paths.claude_profile()
    paths.chain_file(mine).write_text(_counting_command(tmp_path, "mine"), encoding="utf-8")
    assert statusline.build_line(raw, mine) == f"mine {len(raw)}"


def test_profiles_keep_separate_figures(monkeypatch, tmp_path):
    from quota_tray.claude_reader import read_newest

    payload_a = {"rate_limits": {"five_hour": {"used_percentage": 91, "resets_at": 4000000000}}}
    payload_b = {"rate_limits": {"seven_day": {"used_percentage": 10, "resets_at": 4000000000}}}
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "a"))
    statusline.record(payload_a, now=NOW)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "b"))
    line = statusline.record(payload_b, now=NOW + 5)
    assert "5h" not in line  # B never shows A's 5-hour window
    data = read_newest(paths.claude_files())
    assert data.seven_day is not None and data.five_hour is None  # the newest profile, alone


def test_an_unreadable_chained_command_stops_the_connection(monkeypatch):
    profile = paths.claude_profile()
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    paths.chain_file(profile).write_bytes(b"\xff\xfe bad")
    old_hook = '"C:/old/QuotaTray.exe" --statusline --profile ' + profile
    path = _write_settings({"statusLine": {"type": "command", "command": old_hook}})
    messages = []
    assert statusline_setup.connect(lambda _t: True, messages.append) is False
    assert json.loads(path.read_text(encoding="utf-8"))["statusLine"]["command"] == old_hook
    assert paths.chain_file(profile).read_bytes() == b"\xff\xfe bad"


def test_cli_needs_a_choice_before_dropping_an_old_hook_s_command(capsys):
    profile = paths.claude_profile()
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    paths.chain_file(profile).write_text("my-bar", encoding="utf-8")
    old_hook = '"C:/old/QuotaTray.exe" --statusline --profile ' + profile
    path = _write_settings({"statusLine": {"type": "command", "command": old_hook}})
    assert statusline_setup.run_cli(True, False) == 1
    assert json.loads(path.read_text(encoding="utf-8"))["statusLine"]["command"] == old_hook
    assert statusline_setup.run_cli(True, False, drop_chain=True) == 0
    assert not paths.chain_file(profile).exists()


def test_an_edit_at_the_very_last_moment_is_kept(monkeypatch):
    path = _write_settings({"theme": "first"})
    path.with_name(statusline_setup.BACKUP_NAME).write_text("{}", encoding="utf-8")
    plan = statusline_setup.inspect()
    real_fsync = os.fsync

    def edit_then_sync(fd):
        path.write_text(json.dumps({"theme": "second"}), encoding="utf-8")  # another program, right now
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", edit_then_sync)
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    monkeypatch.setattr(os, "fsync", real_fsync)
    assert json.loads(path.read_text(encoding="utf-8")) == {"theme": "second"}
    names = sorted(p.name for p in path.parent.iterdir())
    assert names == ["settings.json", statusline_setup.BACKUP_NAME]  # nothing left behind


def test_a_failed_final_step_puts_the_original_back(monkeypatch):
    path = _write_settings({"theme": "dark"})
    original = path.read_bytes()
    real_put = statusline_setup._install

    def broken(source, target, backup):
        if str(source).endswith(".tmp"):
            raise OSError("disk full")
        real_put(source, target, backup)

    monkeypatch.setattr(statusline_setup, "_install", broken)
    with pytest.raises(OSError):
        statusline_setup.apply(statusline_setup.inspect())
    assert path.read_bytes() == original


def test_history_appends_on_a_new_line(tmp_path):
    from quota_tray.history import History

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps({"t": NOW - 60, "k": "claude", "v": 50}), encoding="utf-8")  # no final line break
    store = History(path)
    store._loaded, store._pruned_at = True, NOW  # no prune now: only the append is tested
    store.record([ProviderData("Claude", Window(30, NOW + 3600), None, NOW)], NOW)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and all(json.loads(line)["k"] == "claude" for line in lines)


def test_percentages_out_of_range_are_ignored(tmp_path):
    from quota_tray.codex_reader import read_codex
    from quota_tray.util import percent

    assert percent(101) is None and percent(10 ** 400) is None and percent(True) is None and percent(50) == 50.0
    root = tmp_path / "sessions" / "2026" / "12" / "19"
    root.mkdir(parents=True)
    bad = {"timestamp": "2026-12-19T10:00:00Z", "type": "tool_output",
           "payload": {"type": "token_count", "rate_limits": {"primary": {"used_percent": 97.0}}}}
    lines = [_event(20.0), json.dumps(bad), _event(101.0)]
    (root / "rollout-x.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert read_codex(tmp_path / "sessions", now=NOW).five_hour.used_percent == 20.0
    assert statusline.record({"rate_limits": {"five_hour": {"used_percentage": 10 ** 400}}}) == ""


# ----- Final fixes -----

windows = pytest.mark.skipif(os.name != "nt", reason="Windows API")


@windows
def test_cleanup_failure_keeps_the_approved_command(tmp_path, monkeypatch):
    profile = paths.claude_profile()
    paths.data_dir().mkdir()
    paths.chain_file(profile).write_text(_counting_command(tmp_path, "stale"), encoding="utf-8")
    approved = _counting_command(tmp_path, "accepted")
    path = _write_settings({"statusLine": {"type": "command", "command": approved}})
    original = path.read_bytes()
    discard = statusline_setup._discard_verified

    def locked(copy, expected):
        with copy.open("rb"):
            discard(copy, expected)

    monkeypatch.setattr(statusline_setup, "_discard_verified", locked)
    messages = []
    assert statusline_setup.connect(lambda _: True, messages.append)
    assert "recovery" in messages[-1] and "nothing was changed" not in messages[-1].lower()
    assert "--statusline" in json.loads(path.read_bytes())["statusLine"]["command"]
    assert statusline.build_line(b'{"session": "x"}', profile) == "accepted 16"
    copy, = path.parent.glob("*.quota-tray-old-*")
    assert copy.read_bytes() == original
    assert statusline_setup.run_cli(True, True) == 1
    assert copy.read_bytes() == original


@windows
def test_last_writer_is_restored_by_a_second_replace(monkeypatch):
    path = _write_settings({"version": 1})
    plan = statusline_setup.inspect()
    install = statusline_setup._install

    def race(source, target, backup):
        path.write_bytes(b'{"version": 2}')
        install(source, target, backup)

    monkeypatch.setattr(statusline_setup, "_install", race)
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    assert path.read_bytes() == b'{"version": 2}'
    assert not list(path.parent.glob("*.quota-tray-old*"))
    assert not paths.chain_pending(plan.profile).exists()


@windows
@pytest.mark.parametrize("during_rollback", [False, True])
def test_two_writers_and_retry_preserve_both_edits(monkeypatch, during_rollback):
    import subprocess
    import sys

    path = _write_settings({"version": 1})
    path.with_name(statusline_setup.BACKUP_NAME).write_bytes(b"{}")
    plan = statusline_setup.inspect()
    replace = statusline_setup._replace_windows

    def edit(n):
        subprocess.run([sys.executable, "-c", "from pathlib import Path; import sys; "
                        "Path(sys.argv[1]).write_bytes(sys.argv[2].encode())",
                        str(path), json.dumps({"version": n})], check=True, timeout=10)

    def race(source, target, backup):
        if source.suffix == ".tmp":
            edit(2)
            replace(source, target, backup)
            assert target.exists()
            if not during_rollback:
                edit(3)
        else:
            edit(3)
            replace(source, target, backup)

    monkeypatch.setattr(statusline_setup, "_replace_windows", race)
    with pytest.raises(statusline_setup.RecoveryRequired):
        statusline_setup.apply(plan)
    assert statusline_setup.run_cli(True, False) == 1
    copies = [path, *path.parent.glob("*.quota-tray-old*")]
    assert sorted(json.loads(p.read_bytes())["version"] for p in copies) == [2, 3]
    assert json.loads(path.read_bytes())["version"] == (2 if during_rollback else 3)
    assert path.with_name(statusline_setup.BACKUP_NAME).read_bytes() == b"{}"


@windows
def test_interrupted_install_suspends_forwarding_and_blocks_retry(tmp_path):
    import subprocess
    import sys

    paths.data_dir().mkdir()
    profile = paths.claude_profile()
    paths.chain_file(profile).write_text(_counting_command(tmp_path, "stale"), encoding="utf-8")
    path = _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    raw = path.read_bytes()
    script = """
import os
from quota_tray import statusline_setup as setup
install = setup._install
def interrupt(*args):
    install(*args)
    os._exit(37)
setup._install = interrupt
setup.apply(setup.inspect(), chain=True)
"""
    assert subprocess.run([sys.executable, "-c", script], timeout=10).returncode == 37
    assert "--statusline" in json.loads(path.read_bytes())["statusLine"]["command"]
    assert paths.chain_pending(profile).exists()
    assert statusline.build_line(b"{}", profile) == ""
    assert statusline_setup.run_cli(True, True) == 1
    copy, = path.parent.glob("*.quota-tray-old-*")
    assert copy.read_bytes() == raw


def test_a_missing_file_with_legacy_recovery_is_not_a_new_profile():
    path = paths.claude_settings_file()
    path.parent.mkdir()
    copy = path.with_name(path.name + ".quota-tray-old")
    copy.write_bytes(b'{"theme": "original"}')
    messages = []
    assert not statusline_setup.connect(lambda _: True, messages.append)
    assert copy.name in messages[-1]
    assert not path.exists()
    assert copy.read_bytes() == b'{"theme": "original"}'


def test_unreadable_destination_precedes_backup_and_cli_handles_errors(capsys, monkeypatch):
    path = _write_settings({})
    paths.data_dir().mkdir()
    chain = paths.chain_file(paths.claude_profile())
    chain.write_bytes(b"\xff")
    assert statusline_setup.run_cli(True, False) == 1
    assert "permissions" in capsys.readouterr().out
    assert not path.with_name(statusline_setup.BACKUP_NAME).exists()
    assert path.read_bytes() == b"{}" and chain.read_bytes() == b"\xff"
    chain.unlink()

    def fail(*_args):
        raise PermissionError("locked")

    monkeypatch.setattr(statusline_setup, "_backup_once", fail)
    assert statusline_setup.run_cli(True, False) == 1
    assert "permissions" in capsys.readouterr().out


def test_failed_chain_commit_suspends_forwarding(tmp_path, monkeypatch, capsys):
    profile = paths.claude_profile()
    paths.data_dir().mkdir()
    paths.chain_file(profile).write_text(_counting_command(tmp_path, "old"), encoding="utf-8")
    _write_settings({})

    def fail(*_args):
        raise PermissionError("locked")

    monkeypatch.setattr(statusline_setup, "_set_chain", fail)
    assert statusline_setup.run_cli(True, False) == 1
    assert ".pending" in capsys.readouterr().out
    assert statusline.build_line(b"{}", profile) == ""


def test_concurrent_backup_is_not_replaced(monkeypatch):
    path = _write_settings({"version": 1})
    backup = path.with_name(statusline_setup.BACKUP_NAME)
    name = "rename" if os.name == "nt" else "link"
    move = getattr(os, name)

    def race(source, target):
        if target == backup:
            backup.write_bytes(b"earlier")
        move(source, target)

    monkeypatch.setattr(os, name, race)
    statusline_setup.apply(statusline_setup.inspect())
    assert backup.read_bytes() == b"earlier"
    assert not list(path.parent.glob("*.tmp"))


@windows
def test_mutex_failure_is_reported_without_starting(monkeypatch):
    import ctypes
    from types import SimpleNamespace
    from quota_tray import app, cli, dialogs

    def refused(*args):
        ctypes.set_last_error(5)
        return None

    messages = []
    monkeypatch.setattr(ctypes, "WinDLL", lambda *a, **k: SimpleNamespace(CreateMutexW=refused))
    monkeypatch.setattr(cli, "_set_dpi_awareness", lambda: None)
    monkeypatch.setattr(dialogs, "tell", messages.append)
    monkeypatch.setattr(app.TrayApp, "run", lambda _: pytest.fail("unlocked start"))
    assert cli._run_tray(False) == 1
    assert len(messages) == 1 and "5" in messages[0]


def test_legacy_cache_never_supplies_a_missing_window(monkeypatch):
    from quota_tray.claude_reader import read_newest

    paths.data_dir().mkdir()
    paths.claude_file().write_text(json.dumps({"five_hour": {"used_percentage": 91}, "updated_at": NOW}))
    assert not read_newest(paths.claude_files()).has_data()
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    assert statusline.record({"rate_limits": {"seven_day": {"used_percentage": 10}}}, NOW + 1) == "Left 7d 90%"
    data = read_newest(paths.claude_files())
    assert data.five_hour is None and data.profile == "default"


def test_only_generated_profile_names_and_matching_ids_are_used():
    from quota_tray.claude_reader import read_newest

    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 30}}}, NOW)
    for name in ("copy", "123", "a" * 13, "not-a-number", "0123456789ab"):
        paths.claude_file(name).write_text(json.dumps({"updated_at": NOW + 10, "profile": "default",
                                                       "five_hour": {"used_percentage": 90}}))
    assert len(paths.claude_files()) == 3
    assert read_newest(paths.claude_files()).five_hour.used_percent == 30


def test_profile_switch_changes_alerts_and_chart_after_reload(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from quota_tray.app import TrayApp
    from quota_tray.claude_reader import read_newest
    from quota_tray.monitor import Monitor

    now = time.time()
    app = TrayApp()
    app.icon = SimpleNamespace(update_menu=lambda: None)
    app.cfg.sound = False
    app.cfg.notifications = True
    events = []
    app._notify = lambda event, _: events.append((event.provider, event.kind))
    app.monitor = Monitor([lambda: read_newest(paths.claude_files())])
    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 91, "resets_at": now + 5}}}, now)
    app._poll(now)
    first = app.snapshot.get("claude")
    app.flash_key, app.flash_until = "claude", now + 10
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "second"))
    statusline.record({"rate_limits": {"seven_day": {"used_percentage": 10, "resets_at": now + 30}}}, now + 6)
    app._poll(now + 6)
    assert events == [("Claude", "low")] and app.flash_until == 0
    app.history.load(now + 6)
    assert [v for _, v in app.history_series("claude")] == [90]
    assert [v for _, v in app.history_series(first.series_key)] == [9]


def test_same_deadline_in_two_profiles_can_alert_once_each():
    from quota_tray.monitor import Monitor

    data = lambda: ProviderData("Claude", Window(97, NOW + 20), profile=profile)
    monitor = Monitor([data])
    for profile, count in (("default", 1), ("0123456789ab", 1), ("default", 0)):
        assert len(monitor.poll(NOW)[1]) == count


@pytest.mark.parametrize("mode", ["agy", "chain", "stop"])
def test_descendant_with_inherited_output_dies_after_parent_exits(tmp_path, monkeypatch, mode):
    import subprocess
    import sys
    import threading
    from quota_tray import gemini_reader

    started = tmp_path / "started"
    done = tmp_path / "finished"
    child = ("import time, pathlib; "
             f"pathlib.Path({str(started)!r}).touch(); time.sleep(1.6); pathlib.Path({str(done)!r}).touch()")
    parent = tmp_path / "parent.py"
    parent.write_text(f"import subprocess, sys\nsubprocess.Popen([sys.executable, '-c', {child!r}])\n")
    args = [sys.executable, str(parent)]
    monkeypatch.setattr(gemini_reader, "_stopping", False)
    monkeypatch.setattr(gemini_reader, "TIMEOUT_SECONDS", 1)
    monkeypatch.setattr(statusline, "CHAIN_TIMEOUT_SECONDS", 1)
    if mode == "stop":
        owners = set()
        communicate = subprocess.Popen.communicate

        def collect(self, *args, **kwargs):
            owners.add(threading.get_ident())
            return communicate(self, *args, **kwargs)

        monkeypatch.setattr(subprocess.Popen, "communicate", collect)
        monkeypatch.setattr(gemini_reader, "TIMEOUT_SECONDS", 10)
        worker = threading.Thread(target=gemini_reader.run_cli, args=(args,))
        worker.start()
        try:
            for _ in range(150):
                if started.exists():
                    break
                time.sleep(0.02)
            with gemini_reader._running_lock:
                command, = gemini_reader._running
            assert command.process.wait(timeout=2) == 0
        finally:
            gemini_reader.stop_running()
            worker.join(timeout=3)
        assert not worker.is_alive() and owners == {worker.ident}
    elif mode == "agy":
        assert gemini_reader.run_cli(args) is None
    else:
        paths.data_dir().mkdir()
        profile = paths.claude_profile()
        paths.chain_file(profile).write_text(f'"{sys.executable}" "{parent}"', encoding="utf-8")
        assert statusline.build_line(b"{}", profile) == ""
    assert started.exists()
    time.sleep(1.75)
    assert not done.exists() and not gemini_reader._running


@windows
def test_command_never_runs_if_job_assignment_fails(tmp_path, monkeypatch):
    import sys
    from quota_tray import gemini_reader, winjob

    witness = tmp_path / "ran"
    monkeypatch.setattr(winjob, "_assign", lambda *_: False)
    assert gemini_reader.run_cli([sys.executable, "-c", f"open({str(witness)!r},'w').close()"]) is None
    assert not witness.exists()


def test_stable_poll_retries_menu_after_failure():
    from types import SimpleNamespace
    from quota_tray.app import TrayApp

    app = TrayApp(demo=True)
    attempts = []

    def rebuild():
        attempts.append(True)
        if len(attempts) == 1:
            raise OSError("menu failed")

    app.icon = SimpleNamespace(update_menu=rebuild)
    for i in range(3):
        app._poll(time.time() + i)
    assert len(attempts) == 2


@windows
def test_automatic_and_requested_menu_updates_run_on_icon_thread(monkeypatch):
    import threading
    from pystray._util import win32
    from quota_tray.app import TrayApp

    calls, messages = [], []

    class Base:
        def __init__(self):
            self._message_handlers, self._hwnd = {}, 123

        def update_menu(self):
            calls.append(threading.get_ident())

        def _on_notify(self, wparam, lparam):
            self.update_menu()
            if lparam == win32.WM_RBUTTONUP:
                assert not calls  # no native rebuild while the popup is open

    def post(hwnd, message, *_args):
        messages.append(message)
        return True

    monkeypatch.setattr(win32, "PostMessage", post)
    app = TrayApp(demo=True)
    app.icon = app._icon_class(Base)()
    worker = threading.Thread(target=app._update_menu)
    worker.start()
    worker.join(timeout=3)
    assert not calls and len(messages) == 1
    app.icon._on_notify(0, win32.WM_RBUTTONUP)
    app.icon._message_handlers[messages[0]](0, 0)
    app.icon._on_notify(0, win32.WM_LBUTTONUP)
    assert calls == [threading.get_ident()] * 3


def test_smoke_checks_default_and_custom_profile_even_with_inherited_profile(monkeypatch):
    import subprocess
    import sys
    from tools import smoke_exe

    run = subprocess.run
    profiles = []

    def source(args, **kwargs):
        if "--statusline" in args:
            profiles.append(kwargs["env"].get("CLAUDE_CONFIG_DIR"))
        return run([sys.executable, "-m", "quota_tray", *args[1:]], **kwargs)

    monkeypatch.setattr(subprocess, "run", source)
    assert smoke_exe.main("test") == 0
    assert len(profiles) == 2 and profiles[0] is None
    assert profiles[1] and profiles[1] != os.environ["CLAUDE_CONFIG_DIR"]


def test_edit_during_chain_commit_keeps_forwarding_suspended(tmp_path, monkeypatch):
    profile = paths.claude_profile()
    path = _write_settings({"statusLine": {"type": "command", "command": _counting_command(tmp_path, "ok")}})
    commit = statusline_setup._set_chain

    def change(*args):
        commit(*args)
        path.write_bytes(b'{"new": true}')

    monkeypatch.setattr(statusline_setup, "_set_chain", change)
    assert statusline_setup.run_cli(True, True) == 1
    assert path.read_bytes() == b'{"new": true}'
    assert paths.chain_pending(profile).exists()
    assert statusline.build_line(b"{}", profile) == ""


def test_new_profile_cannot_replace_a_file_created_during_install(monkeypatch):
    plan = statusline_setup.inspect()
    install = statusline_setup._install

    def race(source, target, backup):
        target.write_bytes(b'{"other": true}')
        install(source, target, backup)

    monkeypatch.setattr(statusline_setup, "_install", race)
    with pytest.raises(statusline_setup.SettingsChanged):
        statusline_setup.apply(plan)
    assert plan.path.read_bytes() == b'{"other": true}'
    assert not paths.chain_pending(plan.profile).exists()
