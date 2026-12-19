from quota_tray.model import FIVE_HOUR, SEVEN_DAY, Window
from quota_tray.pacing import CLOSE, ON_PACE, RUNS_OUT, SPENT, forecast

HOUR = 3600


def five_hour(used, elapsed):
    """A 5-hour window `elapsed` seconds after it started (now = 0)."""
    return Window(used, 5 * HOUR - elapsed)


def test_on_pace():
    pace = forecast(five_hour(20, 2.5 * HOUR), FIVE_HOUR, 0)  # 20 % used at half time: 40 % by the end
    assert pace.status == ON_PACE and round(pace.left_at_reset) == 60


def test_close():
    pace = forecast(five_hour(47, 2.5 * HOUR), FIVE_HOUR, 0)  # 94 % by the end
    assert pace.status == CLOSE


def test_runs_out_with_a_time():
    pace = forecast(five_hour(80, 2 * HOUR), FIVE_HOUR, 0)  # 40 %/h: 100 % at 2.5 h
    assert pace.status == RUNS_OUT
    assert abs(pace.runs_out_at - (0.5 * HOUR)) < 1  # half an hour from now


def test_spent_and_too_early_and_unknown():
    assert forecast(five_hour(100, HOUR), FIVE_HOUR, 0).status == SPENT
    assert forecast(five_hour(30, 30), FIVE_HOUR, 0) is None  # 30 seconds in: too early
    assert forecast(five_hour(0, HOUR), FIVE_HOUR, 0) is None  # nothing used yet
    assert forecast(Window(50), FIVE_HOUR, 0) is None  # no reset time
    assert forecast(Window(50, -10), FIVE_HOUR, 0) is None  # already reset
    assert forecast(Window(50, 100), "monthly", 0) is None  # unknown window length


def test_weekly_window_uses_seven_days():
    pace = forecast(Window(10, 6 * 86400), SEVEN_DAY, 0)  # 10 % after 1 day: 70 % by the end
    assert pace.status == ON_PACE and round(pace.left_at_reset) == 30
