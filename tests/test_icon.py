from PIL import Image

from quota_tray.icon import (AMBER, BADGE, BADGE_BG, BARS, FLASH_OUTLINE, GREEN, MAX_ROWS, NEUTRAL, RED, IconItem,  # noqa: F401
                             badge_box, bar_layout, color_for, has_logo, logo_image, pick_font, render_icon)
from quota_tray.providers import PROVIDERS, color_of

SIZES = (16, 20, 24, 32, 48)


def item(key="claude", remaining=72.0, five=None, seven=None):
    return IconItem(key, color_of(key), remaining, remaining if five is None else five,
                    remaining if seven is None else seven)


def colours(image):
    data = image.tobytes()
    return {tuple(data[i:i + 4]) for i in range(0, len(data), 4) if data[i + 3] > 0}


def test_color_thresholds():
    assert color_for(100) == GREEN and color_for(51) == GREEN
    assert color_for(50) == AMBER and color_for(20) == AMBER
    assert color_for(19.9) == RED and color_for(0) == RED


def test_every_provider_has_a_logo():
    for provider in PROVIDERS:
        assert has_logo(provider.key), provider.key
        logo = logo_image(provider.key, 16, provider.color)
        assert logo.size == (16, 16) and logo.getchannel("A").getbbox() is not None


def test_icons_have_the_requested_size():
    for size in SIZES:
        for style in (BADGE, BARS):
            for count in range(0, MAX_ROWS + 2):
                image = render_icon([item()] * count, size, style)
                assert image.size == (size, size) and image.mode == "RGBA"


def test_badge_shows_the_logo_at_full_size():
    image = render_icon([item("gemini", 50)], 16, BADGE)
    assert color_of("gemini") in colours(image)
    box = image.getchannel("A").getbbox()
    assert box[2] - box[0] >= 14 and box[3] - box[1] >= 14  # the logo fills the icon


def test_badge_value_uses_the_quota_colour():
    for size in SIZES:
        assert GREEN in colours(render_icon([item(remaining=72)], size))
        assert AMBER in colours(render_icon([item(remaining=40)], size))
        assert RED in colours(render_icon([item(remaining=9)], size))


def test_badge_sits_in_the_bottom_right_corner():
    for size in SIZES:
        x, y, width, height, _font, _scale = badge_box(size)
        assert x + width == size and y + height == size
        assert width <= size * 0.75 and height <= size * 0.6
        image = render_icon([item(remaining=72)], size)
        assert image.getpixel((size - 1, size - 1)) == BADGE_BG


def test_badge_digits_grow_with_the_icon():
    assert badge_box(32)[3] > badge_box(16)[3]


def test_unknown_value_and_full_quota():
    unknown = colours(render_icon([item(remaining=None)], 24))
    assert NEUTRAL in unknown and not unknown & {GREEN, AMBER, RED}
    assert GREEN in colours(render_icon([item(remaining=100)], 24))


def test_full_quota_reads_100_inside_the_badge():
    from quota_tray.icon import value_text

    assert value_text(100) == "i00" and value_text(99.6) == "i00" and value_text(61.2) == "61"
    assert value_text(0) == "0" and value_text(None) == "--"
    for size in SIZES:
        x, y, width, height, _font, _scale = badge_box(size, "i00")
        assert x >= 0 and x + width == size  # the wider badge still fits in the icon
        image = render_icon([item(remaining=100)], size)
        badge = image.crop((x, y, size, size))
        assert GREEN in colours(badge)


def test_missing_logo_falls_back_to_a_dot():
    image = render_icon([IconItem("unknown", (1, 2, 3, 255), 50)], 16)
    assert (1, 2, 3, 255) in colours(image)


def test_flash_turns_the_badge_yellow():
    normal = render_icon([item()], 24)
    flash = render_icon([item()], 24, highlight=True)
    assert normal.tobytes() != flash.tobytes()
    assert FLASH_OUTLINE in colours(flash)


def test_double_bar_shows_two_providers():
    image = render_icon([item("claude", 80), item("chatgpt", 40)], 24, BARS)
    found = colours(image)
    assert {GREEN, AMBER} <= found and {color_of("claude"), color_of("chatgpt")} <= found


def test_double_bar_with_one_provider_shows_both_windows():
    size = 24
    image = render_icon([item(remaining=40, five=90, seven=40)], size, BARS)
    top, bottom, height = bar_layout(size)
    x = height + max(1, height // 5) + 1
    assert image.getpixel((x, top + height // 2)) == GREEN
    assert image.getpixel((x, bottom + height // 2)) == AMBER


def test_double_bar_flash_looks_different():
    pair = [item("claude", 80), item("chatgpt", 40)]
    assert render_icon(pair, 32, BARS).tobytes() != render_icon(pair, 32, BARS, highlight=True).tobytes()


def test_font_choice():
    small, big = pick_font(7, 16), pick_font(14, 10)
    assert small is not None and big is not None and big[1] > small[1]
    assert pick_font(3, 3) is None


def test_no_provider_draws_a_placeholder():
    assert isinstance(render_icon([], 16), Image.Image)
