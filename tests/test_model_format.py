from datetime import timezone

from quota_tray import i18n
from quota_tray.formatting import compact_line, fmt_age, fmt_clock, fmt_duration, fmt_pace, tooltip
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


def _providers(claude_age=0.0):
    claude = ProviderData("Claude", Window(28, NOW + 1 * 3600), Window(39, NOW + 3 * 86400), NOW - claude_age)
    chatgpt = ProviderData("ChatGPT", Window(15, NOW + 3600), Window(60, NOW + 5 * 86400), NOW)
    return [claude, chatgpt]


def test_tooltip_has_two_lines_within_the_limit():
    text = tooltip(_providers(), NOW, timezone.utc)
    lines = text.split("\n")
    assert len(lines) == 2
    assert lines[0].startswith("Claude 5h 72% (18:06)")
    assert "7d 61%" in lines[0]
    assert len(text) <= 127


def test_tooltip_french_percent_style():
    i18n.set_language("fr")
    text = tooltip(_providers(), NOW, timezone.utc)
    assert "5h 72 %" in text and "7j 61 %" in text


def test_tooltip_without_data_and_with_old_data():
    text = tooltip([ProviderData("Claude"), _providers()[1]], NOW, timezone.utc)
    assert "Claude: no data" in text
    text = tooltip(_providers(claude_age=7 * 3600), NOW, timezone.utc)
    assert "[7 h ago]" in text


def test_tooltip_never_exceeds_127_characters():
    long = ProviderData("ChatGPT", Window(15, NOW + 86400 * 2), Window(60, NOW + 86400 * 5), NOW - 9 * 86400)
    for language in ("en", "fr"):
        i18n.set_language(language)
        assert len(tooltip([long] * 3, NOW, timezone.utc)) <= 127


def test_three_providers_fall_back_to_compact_lines():
    gemini = ProviderData("Gemini", Window(9, NOW + 3600), Window(30, NOW + 4 * 86400), NOW)
    text = tooltip(_providers() + [gemini], NOW, timezone.utc)
    assert len(text) <= 127 and len(text.split("\n")) == 3
    assert compact_line(gemini, NOW, timezone.utc) == "Gemini 70% (Wed 17:06)"


def test_limiting_window_and_snapshot_lookup():
    claude, chatgpt = _providers()
    assert claude.limiting(NOW)[0] == SEVEN_DAY
    assert Snapshot((claude, chatgpt)).get("chatgpt") is chatgpt
    assert claude.key == "claude"


def test_pace_text_in_both_languages():
    window = Window(80, NOW + 3 * 3600)  # 80 % used after 2 h of 5: runs out in 30 min
    assert fmt_pace(window, FIVE_HOUR, NOW, timezone.utc) == "At this rate, runs out around 17:36"
    i18n.set_language("fr")
    assert fmt_pace(window, FIVE_HOUR, NOW, timezone.utc) == "À ce rythme, épuisé vers 17:36"
    assert fmt_pace(Window(1, NOW + 3600), SEVEN_DAY, NOW) is not None


def test_warning_sign_when_a_window_will_run_out_before_its_reset():
    from quota_tray.formatting import WARNING_SIGN, runs_out_early

    fast = ProviderData("Claude", Window(80, NOW + 3 * 3600), None, NOW)  # 80 % used after 2 h of 5
    calm = ProviderData("Claude", Window(20, NOW + 3 * 3600), None, NOW)
    assert runs_out_early(fast, NOW) and not runs_out_early(calm, NOW)
    assert tooltip([fast], NOW, timezone.utc).startswith(WARNING_SIGN + "Claude")
    assert not tooltip([calm], NOW, timezone.utc).startswith(WARNING_SIGN)
    assert compact_line(fast, NOW, timezone.utc).startswith(WARNING_SIGN)
