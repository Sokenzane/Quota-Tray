import os
import shutil
from pathlib import Path

from quota_tray.claude_reader import read_claude
from quota_tray.codex_reader import read_codex

DATA = Path(__file__).parent / "data"


def _sessions(tmp_path, newest_day="19"):
    """Copy of the sample sessions, with the modification times set explicitly."""
    root = tmp_path / "sessions"
    shutil.copytree(DATA / "sessions", root)
    for day, stamp in (("18", 1_797_000_000), ("19", 1_797_600_000)):
        if day == newest_day:
            stamp += 10_000_000
        for file in (root / "2026" / "12" / day).glob("*.jsonl"):
            os.utime(file, (stamp, stamp))
    return root


def test_codex_takes_the_last_valid_line_and_ignores_a_cut_one(tmp_path):
    data = read_codex(_sessions(tmp_path))
    assert data.five_hour.used_percent == 25.0
    assert data.five_hour.resets_at == 1797716655
    assert data.seven_day.used_percent == 15.0
    assert data.seven_day.resets_at == 1798194323
    assert data.updated_at is not None


def test_codex_missing_folder():
    assert not read_codex(DATA / "does-not-exist").has_data()


def test_codex_newest_file_wins(tmp_path):
    assert read_codex(_sessions(tmp_path, newest_day="18")).five_hour.used_percent == 90.0


def test_claude_full_read():
    data = read_claude(DATA / "claude_ok.json")
    assert data.five_hour.used_percent == 28
    assert data.five_hour.resets_at == 1797716655
    assert data.seven_day.used_percent == 39.5
    assert data.seven_day.resets_at is not None  # given as an ISO date in the sample
    assert data.updated_at == 1797700000


def test_claude_missing_or_invalid_file(tmp_path):
    assert not read_claude(tmp_path / "nothing.json").has_data()
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert not read_claude(bad).has_data()
    bad.write_text("[1, 2]", encoding="utf-8")
    assert not read_claude(bad).has_data()
