from quota_tray.model import FIVE_HOUR, ProviderData, Window
from quota_tray.monitor import Monitor


def _provider(name, reset, used=30.0):
    return ProviderData(name, Window(used, reset), None, 1000.0)


def _summary(events):
    return [(e.kind, e.provider, e.window) for e in events]


def test_snapshot_keeps_the_reader_order():
    monitor = Monitor([lambda: ProviderData("Claude"), lambda: ProviderData("ChatGPT"), lambda: ProviderData("Gemini")])
    snapshot, _ = monitor.poll(1000.0)
    assert [p.key for p in snapshot.providers] == ["claude", "chatgpt", "gemini"]
    assert snapshot.get("gemini").name == "Gemini" and snapshot.get("nope") is None


def test_reset_is_detected_once_and_not_at_startup():
    reset = {"at": 1100.0}
    monitor = Monitor([lambda: _provider("Claude", reset["at"]), lambda: ProviderData("ChatGPT")])
    assert monitor.poll(1000.0)[1] == []
    assert monitor.poll(1099.0)[1] == []
    events = monitor.poll(1101.0)[1]
    assert _summary(events) == [("reset", "Claude", FIVE_HOUR)]
    assert events[0].resets_at == 1100.0
    assert monitor.poll(1130.0)[1] == []


def test_a_reset_already_in_the_past_stays_silent():
    monitor = Monitor([lambda: _provider("Claude", 500.0)])
    assert monitor.poll(1000.0)[1] == []
    assert monitor.poll(1020.0)[1] == []


def test_low_quota_alert_fires_once_per_window():
    monitor = Monitor([lambda: ProviderData("Claude"), lambda: _provider("Gemini", 5000.0, used=95.0)])
    assert [(e.kind, e.provider) for e in monitor.poll(1000.0)[1]] == [("low", "Gemini")]
    assert monitor.poll(1020.0)[1] == []


def test_a_new_window_can_alert_again():
    reset = {"at": 5000.0}
    monitor = Monitor([lambda: _provider("ChatGPT", reset["at"], used=95.0)])
    assert len(monitor.poll(1000.0)[1]) == 1
    reset["at"] = 9000.0  # the window changed
    assert [e.kind for e in monitor.poll(1020.0)[1]] == ["low"]
