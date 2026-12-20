"""Measured figures versus figures assumed after a reset, and the time of each reading."""
import json

from quota_tray import i18n, paths, statusline
from quota_tray.claude_reader import read_claude
from quota_tray.formatting import compact_line, fmt_remaining, provider_line
from quota_tray.history import History
from quota_tray.model import CLAUDE, ProviderData, Window

NOW = 1797700000.0


def test_a_window_is_estimated_only_after_its_reset():
    window = Window(80, NOW + 60)
    assert not window.estimated(NOW) and fmt_remaining(window, NOW) == "20%"
    assert window.estimated(NOW + 60) and fmt_remaining(window, NOW + 60) == "~100%"
    assert not Window(80).estimated(NOW)  # no reset time known: nothing is assumed


def test_the_tooltip_marks_an_assumed_figure():
    data = ProviderData(CLAUDE, Window(90, NOW - 10), Window(40, NOW + 86400), NOW - 600)
    assert "5h ~100%" in provider_line(data, NOW)
    assert "7d 60%" in provider_line(data, NOW)
    assert "~" not in compact_line(data, NOW)  # the limiting window (7 days) is a real reading


def test_each_window_keeps_the_time_of_its_own_reading():
    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 30, "resets_at": 4000000000},
                                       "seven_day": {"used_percentage": 50, "resets_at": 4000000000}}}, now=NOW)
    statusline.record({"rate_limits": {"five_hour": {"used_percentage": 35, "resets_at": 4000000000}}},
                      now=NOW + 3600)
    data = read_claude(paths.claude_file(paths.claude_profile()))
    assert data.updated_at == NOW + 3600
    assert data.five_hour.measured_at == NOW + 3600
    assert data.seven_day.measured_at == NOW  # missing from the last reading: its own time is kept


def test_an_older_cache_without_times_per_window_still_reads():
    profile = paths.claude_profile()
    path = paths.claude_file(profile)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"five_hour": {"used_percentage": 10, "resets_at": 4000000000},
                                "profile": profile, "updated_at": NOW}), encoding="utf-8")
    data = read_claude(path)
    assert data.five_hour.used_percent == 10 and data.five_hour.measured_at is None


def test_an_assumed_figure_never_enters_the_chart(tmp_path):
    store = History(tmp_path / "history.jsonl")
    store.load(now=NOW)
    after_reset = ProviderData(CLAUDE, Window(90, NOW - 10), None, NOW - 600)
    store.record([after_reset], NOW)
    assert store.series("claude", 0) == []
    measured = ProviderData(CLAUDE, Window(30, NOW + 3600), None, NOW)
    store.record([measured], NOW + 120)
    assert store.series("claude", 0) == [(NOW + 120, 70.0)]


def test_new_texts_exist_in_both_languages():
    for language in ("en", "fr"):
        i18n.set_language(language)
        for key in ("detail.reset_done_estimated", "detail.window_measured", "detail.claude_last_reading"):
            assert i18n.t(key, when="10:00", age="1 min", n=1) != key
    i18n.set_language("en")
    assert "terminal" in i18n.t("detail.no_data_claude")
