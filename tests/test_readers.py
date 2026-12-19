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


def test_codex_missing_folder_means_not_installed():
    data = read_codex(DATA / "does-not-exist")
    assert not data.has_data() and not data.available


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


# ----- Gemini through the Antigravity CLI -----

from quota_tray import gemini_reader  # noqa: E402
from quota_tray.gemini_reader import GeminiReader, parse_usage, parse_version  # noqa: E402

NOW = 1797700000.0
USAGE = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [
    {"buckets": [
        {"id": "gemini-5h", "remaining_fraction": 0.75, "reset_time": "2026-12-19T19:00:00Z"},
        {"id": "gemini-weekly", "remaining_fraction": 0.4, "reset_time": "2026-12-24T08:00:00Z"},
        {"id": "3p-5h", "remaining_fraction": 0.1, "reset_time": "2026-12-19T19:00:00Z"},
    ]}]}}}


class FakeCli:
    def __init__(self, version="agy 1.5.30", usage=USAGE):
        self.version = version
        self.usage = usage
        self.calls = []

    def __call__(self, command):
        import json

        self.calls.append(command[1:])
        if command[1:] == ["--version"]:
            return self.version
        return None if self.usage is None else json.dumps(self.usage)


def _reader(cli, clock):
    return GeminiReader(runner=cli, finder=lambda: "C:/agy/agy.exe", clock=lambda: clock["now"])


def test_gemini_usage_is_parsed_and_third_party_pools_ignored():
    five, seven = parse_usage(USAGE, NOW)
    assert round(five.used_percent) == 25 and round(seven.used_percent) == 60
    assert five.resets_at < seven.resets_at


def test_gemini_rejects_bad_documents():
    for bad in ({}, {"status": "ERROR"}, {"status": "SUCCESS", "command": {"name": "other"}}, [], "x"):
        assert parse_usage(bad, NOW) == (None, None)


def test_gemini_skips_disabled_and_expired_buckets():
    doc = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [{"buckets": [
        {"id": "gemini-5h", "remaining_fraction": 0.5, "reset_time": "2020-01-01T00:00:00Z"},
        {"id": "gemini-weekly", "remaining_fraction": 0.5, "disabled": True},
    ]}]}}}
    assert parse_usage(doc, NOW) == (None, None)


def test_version_parsing():
    assert parse_version("agy 1.5.22") == (1, 5, 22)
    assert parse_version("1.10.0-beta") == (1, 10, 0)
    assert parse_version("") is None and parse_version(None) is None


def test_gemini_reader_reads_then_caches_for_two_minutes():
    cli, clock = FakeCli(), {"now": NOW}
    reader = _reader(cli, clock)
    data = reader()
    assert data.available and data.five_hour and data.updated_at == NOW
    assert cli.calls == [["--version"], ["usage", "--json"]]
    clock["now"] += 60
    reader()
    assert len(cli.calls) == 2  # cached
    clock["now"] += 61
    reader()
    assert cli.calls[-1] == ["usage", "--json"] and cli.calls.count(["--version"]) == 2  # checked each run


def test_an_old_agy_is_never_asked_for_usage():
    cli = FakeCli(version="agy 1.5.10")
    data = _reader(cli, {"now": NOW})()
    assert data.available and not data.has_data()
    assert ["usage", "--json"] not in cli.calls


def test_missing_cli_hides_gemini():
    reader = GeminiReader(runner=FakeCli(), finder=lambda: None)
    assert reader().available is False


def test_a_failed_run_keeps_the_last_reading():
    cli, clock = FakeCli(), {"now": NOW}
    reader = _reader(cli, clock)
    first = reader()
    cli.usage = None
    clock["now"] += 200
    assert reader() is first


def test_real_runner_returns_none_for_a_missing_program():
    assert gemini_reader.run_cli(["definitely-not-a-real-program-xyz"]) is None
