"""Drawing of the tray icon.

Two styles:

- BADGE (default): one provider per frame, its logo at full size with the remaining quota in
  a small badge in the corner. With several providers the app rotates through them.
- BARS: the double bar, two providers at once, each a coloured dot and a bar that empties as
  the quota drops (with one provider: its 5-hour and 7-day windows).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional, Sequence, Tuple

from PIL import Image, ImageDraw

GREEN = (47, 191, 113, 255)
AMBER = (240, 160, 48, 255)
RED = (229, 72, 77, 255)
NEUTRAL = (150, 157, 167, 255)  # "no data" text
BADGE_BG = (18, 19, 22, 255)  # behind the value badge
TRACK = (58, 63, 70, 255)  # empty part of a framed bar
TRACK_FLAT = (74, 80, 89, 255)  # empty part of a frameless bar
TRACK_FLAT_UNKNOWN = (52, 57, 64, 255)
OUTLINE = (154, 161, 171, 255)
OUTLINE_UNKNOWN = (106, 112, 121, 255)
FLASH_FILL = (255, 255, 255, 255)
FLASH_OUTLINE = (255, 214, 10, 255)

FRAME_MIN_SIZE = 32  # below this the bars have no frame and fill their whole area
ASSETS = Path(__file__).resolve().parent / "assets"

BADGE, BARS = "badge", "bars"
MAX_ROWS = 2  # providers shown at once with the double bar

# Pixel fonts for the percentages: 3 x 5 for the smallest icons, 5 x 7 when there is room.
FONT_3X5 = {
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"), "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"), "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"), "9": ("111", "101", "111", "001", "111"),
    "-": ("000", "000", "111", "000", "000"),
    "i": ("1", "1", "1", "1", "1"),  # narrow "1", so that "100" fits where two digits do
}
FONT_5X7 = {
    "0": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "i": ("010", "110", "010", "010", "010", "010", "111"),  # narrow "1" for "100"
}
FONTS = (FONT_5X7, FONT_3X5)


@dataclass(frozen=True)
class IconItem:
    """What the icon needs to know about one provider."""

    key: str  # "claude", "chatgpt"...
    color: Tuple[int, int, int, int]
    remaining: Optional[float]  # limiting quota in %, None if unknown
    five_hour: Optional[float] = None  # remaining % of each window (bars of a single provider)
    seven_day: Optional[float] = None


_thresholds = {"warn": 50.0, "critical": 20.0}


def set_thresholds(warn: float, critical: float) -> None:
    """Where the colours change: amber at `warn` % left and below, red under `critical` %."""
    _thresholds["warn"], _thresholds["critical"] = float(warn), float(critical)


def color_for(remaining: float) -> tuple:
    """Green above the warning threshold (50 %), amber down to the critical one (20 %), red below."""
    if remaining > _thresholds["warn"]:
        return GREEN
    if remaining >= _thresholds["critical"]:
        return AMBER
    return RED


def icon_margin(size: int) -> int:
    return 0 if size < FRAME_MIN_SIZE else 2


def gap_for(size: int) -> int:
    return max(1, size // 16)


# ----- layouts -----

def bar_layout(size: int) -> Tuple[int, int, int]:
    """(top y, bottom y, height) of two stacked rows, as in the classic double-bar icon."""
    if size < FRAME_MIN_SIZE:
        height = round(size * 0.375)  # 6 px at 16, 9 px at 24
        gap = 2 if size <= 20 else 3
    else:
        height = round(size * 0.3)
        gap = max(2, round(size * 0.12))
    top = (size - (2 * height + gap)) // 2
    return top, top + height + gap, height


# ----- markers -----

@lru_cache(maxsize=64)
def _mask(key: str, side: int) -> Optional[Image.Image]:
    """The provider's mark as an alpha mask of side x side pixels, or None if there is none."""
    try:
        with Image.open(ASSETS / f"{key}.png") as source:
            alpha = source.convert("RGBA").getchannel("A")
    except (OSError, ValueError):
        return None
    return alpha.resize((side, side), Image.LANCZOS)


def logo_image(key: str, side: int, color: tuple) -> Optional[Image.Image]:
    """The provider's logo tinted with `color`, side x side pixels, or None if there is none."""
    mask = _mask(key, side)
    if mask is None:
        return None
    tinted = Image.new("RGBA", (side, side), color)
    tinted.putalpha(mask)
    return tinted


def has_logo(key: str) -> bool:
    return (ASSETS / f"{key}.png").is_file()


def _draw_dot(image: Image.Image, color: tuple, x: int, y: int, side: int) -> None:
    ImageDraw.Draw(image).ellipse([x, y, x + side - 1, y + side - 1], fill=color)


# ----- values -----

def _text_box(font: dict, scale: int, chars: int) -> Tuple[int, int]:
    glyph = next(iter(font.values()))
    width = (len(glyph[0]) * chars + (chars - 1)) * scale
    return width, len(glyph) * scale


def pick_font(width: int, height: int) -> Optional[Tuple[dict, int]]:
    """Largest (font, scale) whose two-digit text fits in width x height."""
    for scale in (3, 2, 1):
        for font in FONTS:
            w, h = _text_box(font, scale, 2)
            if w <= width and h <= height:
                return font, scale
    return None


def _text_width(text: str, font: dict, scale: int) -> int:
    """Width in pixels of `text`, glyphs separated by one (scaled) pixel."""
    widths = [len(font[char][0]) for char in text if char in font]
    return (sum(widths) + max(0, len(widths) - 1)) * scale


def _draw_text(draw: ImageDraw.ImageDraw, text: str, font: dict, scale: int, x: int, y: int, color: tuple) -> None:
    left = x
    for char in text:
        rows = font.get(char)
        if rows is None:
            continue
        for r, bits in enumerate(rows):
            for c, bit in enumerate(bits):
                if bit == "1":
                    draw.rectangle([left + c * scale, y + r * scale,
                                    left + (c + 1) * scale - 1, y + (r + 1) * scale - 1], fill=color)
        left += (len(rows[0]) + 1) * scale


def value_text(remaining: Optional[float]) -> str:
    """Text of the badge: the rounded value, "--" when unknown. 100 uses a narrow "1" ("i")."""
    if remaining is None:
        return "--"
    text = str(round(remaining))
    return "i00" if text == "100" else text


def _draw_bar(draw: ImageDraw.ImageDraw, x0: int, x1: int, y0: int, height: int,
              remaining: Optional[float], highlight: bool, framed: bool) -> None:
    y1 = y0 + height - 1
    if x1 < x0 or height <= 0:
        return
    if framed:
        outline = FLASH_OUTLINE if highlight else (OUTLINE_UNKNOWN if remaining is None else OUTLINE)
        draw.rectangle([x0, y0, x1, y1], fill=outline)
        x0, x1, y0, y1 = x0 + 1, x1 - 1, y0 + 1, y1 - 1
        draw.rectangle([x0, y0, x1, y1], fill=TRACK)
    else:
        track = FLASH_OUTLINE if highlight else (TRACK_FLAT_UNKNOWN if remaining is None else TRACK_FLAT)
        draw.rectangle([x0, y0, x1, y1], fill=track)
    if remaining is None:
        return
    fill_w = round((x1 - x0 + 1) * max(0.0, min(100.0, remaining)) / 100.0)
    if remaining > 0:
        fill_w = max(1, fill_w)
    if fill_w > 0:
        draw.rectangle([x0, y0, x0 + fill_w - 1, y1], fill=FLASH_FILL if highlight else color_for(remaining))


# ----- frames -----

def badge_box(size: int, text: str = "00") -> Tuple[int, int, int, int, dict, int]:
    """(x, y, width, height, font, scale) of the value badge in the bottom-right corner.

    The font is chosen for two digits; a wider text ("100") widens the badge to the left.
    """
    font, scale = pick_font(round(size * 0.62), round(size * 0.45)) or (FONT_3X5, 1)
    text_w, text_h = _text_width(text, font, scale), len(font["0"]) * scale
    pad = max(1, scale)
    width = max(_text_box(font, scale, 2)[0], text_w) + 2 * pad
    height = text_h + 2 * pad
    return size - width, size - height, width, height, font, scale


def _render_badge(image: Image.Image, item: IconItem, size: int, highlight: bool) -> None:
    logo = logo_image(item.key, size, item.color)
    if logo is None:
        _draw_dot(image, item.color, 0, 0, size)
    else:
        image.alpha_composite(logo)
    draw = ImageDraw.Draw(image)
    text = value_text(item.remaining)
    x, y, width, height, font, scale = badge_box(size, text)
    draw.rectangle([x, y, x + width - 1, y + height - 1], fill=FLASH_OUTLINE if highlight else BADGE_BG)
    if highlight:
        color = BADGE_BG
    else:
        color = NEUTRAL if item.remaining is None else color_for(item.remaining)
    w, h = _text_width(text, font, scale), len(font["0"]) * scale
    _draw_text(draw, text, font, scale, x + (width - w + 1) // 2, y + (height - h) // 2, color)


def _render_bars(image: Image.Image, items: Sequence[IconItem], size: int, highlight: bool) -> None:
    draw = ImageDraw.Draw(image)
    margin = icon_margin(size)
    top, bottom, height = bar_layout(size)
    left = margin + height + max(1, height // 5)
    right = size - 1 - margin
    framed = size >= FRAME_MIN_SIZE
    if len(items) == 1:  # one provider: its dot, then its 5-hour and 7-day windows
        item = items[0]
        _draw_dot(image, item.color, margin, (size - height) // 2, height)
        _draw_bar(draw, left, right, top, height, item.five_hour, highlight, framed)
        _draw_bar(draw, left, right, bottom, height, item.seven_day, highlight, framed)
        return
    for item, y in zip(items, (top, bottom)):
        _draw_dot(image, item.color, margin, y, height)
        _draw_bar(draw, left, right, y, height, item.remaining, highlight, framed)


def render_icon(items: Sequence[IconItem], size: int = 32, style: str = BADGE,
                highlight: bool = False) -> Image.Image:
    """RGBA icon of size x size pixels. `highlight` is the reset flash.

    BADGE draws the first item; BARS draws up to MAX_ROWS items.
    """
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shown = list(items) or [IconItem("none", OUTLINE_UNKNOWN, None)]
    if style == BARS:
        _render_bars(image, shown[:MAX_ROWS], size, highlight)
    else:
        _render_badge(image, shown[0], size, highlight)
    return image
