from quota_tray.icon import (AMBER, DOT_CHATGPT, DOT_CLAUDE, GREEN, RED, bar_layout, bars_x_range, color_for,
                             dot_gap, icon_margin, render_icon)

SIZES = (16, 20, 24, 32, 48)


def test_color_thresholds():
    assert color_for(100) == GREEN
    assert color_for(51) == GREEN
    assert color_for(50) == AMBER
    assert color_for(20) == AMBER
    assert color_for(19.9) == RED
    assert color_for(0) == RED


def test_layout_fits_and_bars_do_not_overlap():
    for size in SIZES:
        top, bottom, bar_h = bar_layout(size)
        left, right = bars_x_range(size)
        assert top >= 0 and bottom + bar_h <= size
        assert bottom >= top + bar_h  # the bars do not overlap
        assert left > icon_margin(size) + bar_h and right < size


def test_size_and_independent_bars():
    for size in SIZES:
        image = render_icon(100, 10, size)
        assert image.size == (size, size)
        top, bottom, bar_h = bar_layout(size)
        left, _ = bars_x_range(size)
        x = left + (1 if size >= 32 else 0)  # skip the frame of the larger icons
        assert image.getpixel((x, top + bar_h // 2)) == GREEN
        assert image.getpixel((x, bottom + bar_h // 2)) == RED


def test_fill_is_proportional_and_unknown_is_neutral():
    size = 32
    top, _bottom, bar_h = bar_layout(size)
    y = top + bar_h // 2
    left, right = bars_x_range(size)
    half = render_icon(50, None, size)
    assert half.getpixel((left + 1, y)) == AMBER
    assert half.getpixel((right - 2, y)) != AMBER
    assert render_icon(None, None, size).getpixel((size // 2, y)) not in (GREEN, AMBER, RED)


def test_an_empty_bar_is_not_filled_and_a_tiny_quota_still_shows():
    size = 24
    top, _bottom, bar_h = bar_layout(size)
    left, _ = bars_x_range(size)
    y = top + bar_h // 2
    assert render_icon(0, 0, size).getpixel((left, y)) not in (GREEN, AMBER, RED)
    assert render_icon(1, 1, size).getpixel((left, y)) == RED


def test_dots_identify_each_bar_and_are_round():
    for size in SIZES:
        top, bottom, bar_h = bar_layout(size)
        image = render_icon(80, 80, size)
        cx = icon_margin(size) + bar_h // 2
        assert image.getpixel((cx, top + bar_h // 2)) == DOT_CLAUDE
        assert image.getpixel((cx, bottom + bar_h // 2)) == DOT_CHATGPT
        assert image.getpixel((icon_margin(size), top))[3] == 0  # corner of the square stays empty
        assert dot_gap(size) >= 1


def test_flash_looks_different():
    assert render_icon(80, 80, 32).tobytes() != render_icon(80, 80, 32, highlight=True).tobytes()
