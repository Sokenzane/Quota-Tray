from datetime import timezone

from quota_tray import i18n
from quota_tray.formatting import fmt_age, fmt_clock, fmt_duration, tooltip
from quota_tray.model import FIVE_HOUR, SEVEN_DAY, ProviderData, Snapshot, Window

NOW = 1797700000.0  # 2026-12-19 17:06:40 UTC


def test_remaining_and_passed_reset():
    window = Window(25, NOW + 100)
    assert window.remaining(NOW) == 75
    assert window.remaining(NOW + 100) == 100
    assert Window(130).remaining(NOW) == 0  # clamped


def test_windows_and_limiting_quota():
    data = ProviderData("X", Window(10, NOW + 10), Window(70, NOW + 10))
    assert [key for key, _ in data.windows()] == [FIVE_HOUR, SEVEN_DAY]
    assert data.icon_remaining(NOW) == 30  # the lowest of the two
    assert ProviderData("X").icon_remaining(NOW) is None
    assert not ProviderData("X").has_data()


def test_clock_today_and_other_day():
    assert fmt_clock(NOW + 3600, NOW, timezone.utc) == "18:06"
    assert fmt_clock(NOW + 86400 * 2, NOW, timezone.utc) == "Mon 17:06"
    i18n.set_language("fr")
    assert fmt_clock(NOW + 86400 * 2, NOW, timezone.utc) == "lun. 17:06"


def test_durations_and_ages_in_english():
    assert fmt_duration(30) == "less than 1 min"
    assert fmt_duration(12 * 60) == "12 min"
    assert fmt_duration(3600 + 12 * 60) == "1 h 12"
    assert fmt_duration(2 * 86400 + 3 * 3600) == "2 d 3 h"
    assert fmt_age(None) == "unknown date"
    assert fmt_age(10) == "just now"
    assert fmt_age(5 * 60) == "5 min ago"
    assert fmt_age(7 * 3600) == "7 h ago"
    assert fmt_age(3 * 86400) == "3 d ago"


def test_durations_and_ages_in_french():
    i18n.set_language("fr")
    assert fmt_duration(30) == "moins d'1 min"
    assert fmt_duration(2 * 86400 + 3 * 3600) == "2 j 3 h"
    assert fmt_age(10) == "à l'instant"
    assert fmt_age(5 * 60) == "il y a 5 min"


def _snapshot(claude_age=0.0):
    claude = ProviderData("Claude", Window(28, NOW + 4 * 3600), Window(39, NOW + 3 * 86400), NOW - claude_age)
    chatgpt = ProviderData("ChatGPT", Window(15, NOW + 3600), Window(60, NOW + 5 * 86400), NOW)
    return Snapshot(claude, chatgpt)


def test_tooltip_has_two_lines_within_the_limit():
    text = tooltip(_snapshot(), NOW, timezone.utc)
    lines = text.split("\n")
    assert len(lines) == 2
    assert lines[0].startswith("Claude 5h 72% (21:06)")
    assert "7d 61%" in lines[0]
    assert len(text) <= 127


def test_tooltip_french_percent_style():
    i18n.set_language("fr")
    text = tooltip(_snapshot(), NOW, timezone.utc)
    assert "5h 72 %" in text and "7j 61 %" in text


def test_tooltip_without_data_and_with_old_data():
    text = tooltip(Snapshot(ProviderData("Claude"), _snapshot(claude_age=7 * 3600).claude), NOW, timezone.utc)
    assert "Claude: no data" in text
    text = tooltip(_snapshot(claude_age=7 * 3600), NOW, timezone.utc)
    assert "[7 h ago]" in text


def test_tooltip_never_exceeds_127_characters():
    long = ProviderData("ChatGPT", Window(15, NOW + 86400 * 2), Window(60, NOW + 86400 * 5), NOW - 9 * 86400)
    for language in ("en", "fr"):
        i18n.set_language(language)
        assert len(tooltip(Snapshot(long, long), NOW, timezone.utc)) <= 127
