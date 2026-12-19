from quota_tray.history import EVERY_SECONDS, KEEP_DAYS, ON_CHANGE_SECONDS, History
from quota_tray.model import ProviderData, Window

T0 = 1797700000.0


def provider(used, name="Claude"):
    return ProviderData(name, Window(used, T0 + 10 * 86400), None, T0)


def test_readings_are_recorded_and_throttled(tmp_path):
    history = History(tmp_path / "h.jsonl")
    history.record([provider(20)], T0)
    history.record([provider(20)], T0 + 60)  # same value, too soon
    history.record([provider(30)], T0 + ON_CHANGE_SECONDS - 1)  # moved, but still too soon
    history.record([provider(30)], T0 + ON_CHANGE_SECONDS)  # moved and a minute later
    history.record([provider(30)], T0 + ON_CHANGE_SECONDS + EVERY_SECONDS)  # unchanged, five minutes later
    assert [v for _, v in history.series("claude", 0)] == [80, 70, 70]


def test_providers_without_data_are_skipped(tmp_path):
    history = History(tmp_path / "h.jsonl")
    history.record([ProviderData("Gemini")], T0)
    assert history.series("gemini", 0) == []


def test_history_survives_a_restart_and_drops_old_readings(tmp_path):
    path = tmp_path / "h.jsonl"
    old = History(path)
    old.record([provider(10)], T0)
    old.record([provider(50)], T0 + KEEP_DAYS * 86400 - 10)
    fresh = History(path)
    fresh.load(now=T0 + KEEP_DAYS * 86400 + 10)  # the first reading is now too old
    assert [v for _, v in fresh.series("claude", 0)] == [50]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1  # the file was pruned too


def test_series_since_and_bad_lines(tmp_path):
    path = tmp_path / "h.jsonl"
    path.write_text('{"t": 1797700000, "k": "claude", "v": 80}\nnot json\n{"t": "x"}\n'
                    '{"t": 1797703600, "k": "claude", "v": 75}\n', encoding="utf-8")
    history = History(path)
    history.load(now=T0 + 7200)
    assert history.series("claude", T0 + 1) == [(T0 + 3600, 75.0)]


def test_clear_deletes_the_file(tmp_path):
    path = tmp_path / "h.jsonl"
    history = History(path)
    history.record([provider(10)], T0)
    history.clear()
    assert not path.exists() and history.series("claude", 0) == []
