import json
import os
import subprocess
import sys
from pathlib import Path

from quota_tray import i18n, paths, statusline, statusline_setup

ROOT = Path(__file__).resolve().parent.parent
FUTURE = 4_000_000_000  # 2096: these resets never pass during the tests
PAYLOAD = {"rate_limits": {"five_hour": {"used_percentage": 28, "resets_at": FUTURE},
                           "seven_day": {"used_percentage": 39, "resets_at": FUTURE + 3600}}}


def _saved():
    return json.loads(paths.claude_file(paths.claude_profile()).read_text(encoding="utf-8"))


def test_record_writes_the_file_and_returns_a_line():
    line = statusline.record(PAYLOAD, now=1797700000)
    assert line == "Left 5h 72% · 7d 61%"
    saved = _saved()
    assert saved["five_hour"]["used_percentage"] == 28
    assert saved["seven_day"]["resets_at"] == FUTURE + 3600
    assert saved["updated_at"] == 1797700000


def test_line_follows_the_language():
    i18n.set_language("fr")
    assert statusline.record(PAYLOAD) == "Reste 5h 72 % · 7j 61 %"


def test_a_missing_window_keeps_the_previous_value():
    statusline.record(PAYLOAD)
    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 50, "resets_at": 3}}})
    saved = _saved()
    assert saved["five_hour"]["used_percentage"] == 50
    assert saved["seven_day"]["used_percentage"] == 39


def test_without_rate_limits_nothing_is_written():
    assert statusline.record({"model": {"display_name": "x"}}) == ""
    assert statusline.record("garbage") == ""
    assert not paths.claude_file(paths.claude_profile()).exists()


def test_build_line_survives_invalid_input():
    assert statusline.build_line(b"{not json") == ""
    assert statusline.build_line(b"") == ""


def test_chained_status_line_comes_first():
    paths.data_dir().mkdir(parents=True)
    profile = paths.claude_profile()
    paths.chain_file(profile).write_text(f'"{sys.executable}" -c "print(\'previous bar\')"', encoding="utf-8")
    line = statusline.build_line(json.dumps(PAYLOAD).encode(), profile)
    assert line == "previous bar | Left 5h 72% · 7d 61%"


def test_command_line_end_to_end(tmp_path):
    """The real entry point: JSON on stdin, one line on stdout, file written."""
    env = dict(os.environ, QUOTA_TRAY_DATA_DIR=str(tmp_path / "e2e"), PYTHONPATH=str(ROOT))
    env.pop("CLAUDE_CONFIG_DIR", None)  # the default Claude Code profile: claude.json
    result = subprocess.run([sys.executable, "-m", "quota_tray", "--statusline", "--lang", "en"],
                            input=json.dumps(PAYLOAD).encode(), capture_output=True, env=env,
                            cwd=str(ROOT), timeout=30)
    assert result.returncode == 0
    assert "5h 72%" in result.stdout.decode()
    assert (tmp_path / "e2e" / "claude.json").exists()


# ----- connecting Claude Code -----

def _write_settings(data):
    path = paths.claude_settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_inspect_statuses():
    assert statusline_setup.inspect().status == statusline_setup.FREE  # no settings file yet
    path = _write_settings({"theme": "dark"})
    assert statusline_setup.inspect().status == statusline_setup.FREE
    path.write_text("{broken", encoding="utf-8")
    assert statusline_setup.inspect().status == statusline_setup.INVALID
    _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    assert statusline_setup.inspect().status == statusline_setup.OTHER
    _write_settings({"statusLine": {"type": "static", "text": "hi"}})
    assert statusline_setup.inspect().status == statusline_setup.UNSUPPORTED


def test_apply_keeps_other_settings_and_makes_a_backup():
    path = _write_settings({"theme": "dark"})
    statusline_setup.apply(statusline_setup.inspect())
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["theme"] == "dark"
    assert "--statusline" in saved["statusLine"]["command"]
    assert json.loads(path.with_name(statusline_setup.BACKUP_NAME).read_text(encoding="utf-8")) == {"theme": "dark"}
    assert statusline_setup.inspect().status == statusline_setup.CONNECTED


def test_apply_refuses_to_replace_an_existing_bar_without_chain():
    _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    try:
        statusline_setup.apply(statusline_setup.inspect())
    except ValueError:
        pass
    else:
        raise AssertionError("an existing status line must not be replaced silently")


def test_apply_with_chain_saves_the_previous_command():
    _write_settings({"statusLine": {"type": "command", "command": "my-bar"}})
    statusline_setup.apply(statusline_setup.inspect(), chain=True)
    assert paths.chain_file(paths.claude_profile()).read_text(encoding="utf-8") == "my-bar"
    assert statusline_setup.inspect().status == statusline_setup.CONNECTED


def test_an_older_quota_tray_entry_is_replaced_without_chaining():
    _write_settings({"statusLine": {"type": "command", "command": '"C:/old/python.exe" "C:/old/Quota-Tray/run.pyw" --statusline'}})
    plan = statusline_setup.inspect()
    assert plan.status == statusline_setup.FREE
    statusline_setup.apply(plan)
    assert not paths.chain_file(paths.claude_profile()).exists()


def test_interactive_connect_flow():
    messages = []
    answers = iter([False, True])
    ask = lambda text: next(answers)  # noqa: E731
    assert statusline_setup.connect(ask, messages.append) is False  # the user said no
    assert statusline_setup.inspect().status == statusline_setup.FREE
    assert statusline_setup.connect(ask, messages.append) is True
    assert "Restart Claude Code" in messages[-1]
    assert statusline_setup.connect(ask, messages.append) is False  # already connected
    assert "already connected" in messages[-1]


def test_cli_dry_run_then_apply(capsys):
    assert statusline_setup.run_cli(do_apply=False, chain=False) == 0
    assert "Nothing was changed" in capsys.readouterr().out
    assert not paths.claude_settings_file().exists()
    assert statusline_setup.run_cli(do_apply=True, chain=False) == 0
    assert paths.claude_settings_file().exists()


def test_a_chained_quota_tray_command_is_never_run(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("a recursive hook must not even be started")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    paths.data_dir().mkdir(parents=True)
    profile = paths.claude_profile()
    paths.chain_file(profile).write_text('"C:/x/QuotaTray.exe" --statusline', encoding="utf-8")
    assert statusline.build_line(json.dumps(PAYLOAD).encode(), profile) == "Left 5h 72% · 7d 61%"


def test_no_chaining_inside_a_chained_call(monkeypatch):
    paths.data_dir().mkdir(parents=True)
    profile = paths.claude_profile()
    paths.chain_file(profile).write_text(f'"{sys.executable}" -c "print(\'previous bar\')"', encoding="utf-8")
    monkeypatch.setenv(statusline.CHAIN_GUARD, "1")
    assert "previous bar" not in statusline.build_line(json.dumps(PAYLOAD).encode(), profile)


def test_the_original_backup_is_never_overwritten():
    path = _write_settings({"theme": "original"})
    statusline_setup.apply(statusline_setup.inspect())
    path.write_text(json.dumps({"theme": "changed later"}), encoding="utf-8")  # e.g. user disconnected by hand
    statusline_setup.apply(statusline_setup.inspect())
    backup = json.loads(path.with_name(statusline_setup.BACKUP_NAME).read_text(encoding="utf-8"))
    assert backup == {"theme": "original"}


def test_settings_write_leaves_no_temporary_file():
    path = _write_settings({"theme": "dark"})
    statusline_setup.apply(statusline_setup.inspect())
    assert sorted(p.name for p in path.parent.iterdir()) == ["settings.json", statusline_setup.BACKUP_NAME]


def test_only_quota_tray_commands_count_as_ours():
    assert statusline_setup.is_ours('"C:/Apps/QuotaTray/QuotaTray.exe" --statusline')
    assert statusline_setup.is_ours('"C:/py/pythonw.exe" "D:/Tools/Quota-Tray/run.pyw" --statusline')
    assert not statusline_setup.is_ours('"C:/other/run.pyw" --statusline')
    assert not statusline_setup.is_ours("my-bar --statusline")
