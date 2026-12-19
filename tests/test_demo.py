from quota_tray.demo import DemoState, demo_history
from quota_tray.formatting import runs_out_early
from quota_tray.monitor import Monitor

NOW = 1797700000.0


def state(clock):
    return DemoState(clock=lambda: clock["now"])


def test_demo_starts_with_three_services_and_a_reset_soon():
    clock = {"now": NOW}
    demo = state(clock)
    data = [read() for read in demo.readers()]
    assert [d.key for d in data] == ["claude", "chatgpt", "gemini"]
    assert data[0].five_hour.resets_at == NOW + 8


def test_reset_action_is_seen_as_a_real_reset():
    clock = {"now": NOW}
    demo = state(clock)
    monitor = Monitor(demo.readers())
    monitor.poll(NOW)
    demo.reset_soon("chatgpt")
    clock["now"] = NOW + 4
    events = monitor.poll(clock["now"])[1]
    assert ("reset", "ChatGPT") in [(e.kind, e.provider) for e in events]


def test_low_running_out_full_and_no_data():
    clock = {"now": NOW}
    demo = state(clock)
    monitor = Monitor(demo.readers(), low_threshold=5)
    monitor.poll(NOW)
    demo.low("claude")
    assert ("low", "Claude") in [(e.kind, e.provider) for e in monitor.poll(NOW + 1)[1]]
    demo.running_out("gemini")
    assert runs_out_early(demo.providers["gemini"].data(NOW), NOW)
    demo.full("chatgpt")
    assert demo.providers["chatgpt"].data(NOW).icon_remaining(NOW) == 100
    demo.toggle_data("claude")
    assert not demo.providers["claude"].data(NOW).has_data()
    demo.toggle_data("claude")
    assert demo.providers["claude"].data(NOW).has_data()


def test_restart_brings_back_the_starting_picture():
    clock = {"now": NOW}
    demo = state(clock)
    demo.full("claude")
    demo.reset_all()
    assert demo.providers["claude"].five_used == 28


def test_demo_history_covers_24_hours_and_refills():
    history = demo_history(NOW)
    assert set(history) == {"claude", "chatgpt", "gemini"}
    for points in history.values():
        assert points[0][0] == NOW - 24 * 3600 and points[-1][0] <= NOW
        values = [v for _, v in points]
        assert all(0 <= v <= 100 for v in values)
        assert max(values) > 90 and min(values) < 60  # drains and refills
