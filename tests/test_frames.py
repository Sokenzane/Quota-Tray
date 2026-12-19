from quota_tray.frames import build_frames, pick_frame
from quota_tray.icon import BADGE, BARS


def test_badge_has_one_provider_per_frame():
    assert build_frames(["a", "b", "c"], BADGE) == [["a"], ["b"], ["c"]]
    assert build_frames(["a"], BADGE) == [["a"]]


def test_double_bar_makes_pages_of_two():
    assert build_frames(["a", "b"], BARS) == [["a", "b"]]
    assert build_frames(["a", "b", "c"], BARS) == [["a", "b"], ["c"]]


def test_nothing_to_show_gives_one_empty_frame():
    assert build_frames([], BADGE) == [[]]


def test_frames_turn_with_time():
    frames = [["a"], ["b"], ["c"]]
    assert [pick_frame(frames, t, 5) for t in (0, 4.9, 5, 10, 15)] == [0, 0, 1, 2, 0]
    assert pick_frame([["a"]], 123, 5) == 0


def test_focus_wins_over_time():
    frames = build_frames(list("abc"), BARS)
    assert pick_frame(frames, 0, 5, focus=2) == 1  # "c" is on the second page
    assert pick_frame([["a"], ["b"]], 0, 5, focus=1) == 1
