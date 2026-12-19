"""The "double bar" tray icon: top bar = Claude, bottom bar = ChatGPT.

Each bar empties as the quota drops. A coloured dot on the left tells which is which:
orange for Claude, mint green for ChatGPT.
"""
from __future__ import annotations

from typing import Optional, Tuple

from PIL import Image, ImageDraw

GREEN = (47, 191, 113, 255)
AMBER = (240, 160, 48, 255)
RED = (229, 72, 77, 255)
TRACK = (58, 63, 70, 255)  # empty part of a framed bar
TRACK_FLAT = (74, 80, 89, 255)  # empty part of a frameless bar
TRACK_FLAT_UNKNOWN = (52, 57, 64, 255)
OUTLINE = (154, 161, 171, 255)
OUTLINE_UNKNOWN = (106, 112, 121, 255)
FLASH_FILL = (255, 255, 255, 255)
FLASH_OUTLINE = (255, 214, 10, 255)
DOT_CLAUDE = (217, 119, 87, 255)
DOT_CHATGPT = (16, 163, 127, 255)

FRAME_MIN_SIZE = 32  # below this the bars have no frame and fill the whole icon


def color_for(remaining: float) -> tuple:
    """Green above 50 %, amber from 50 % to 20 %, red below."""
    if remaining > 50:
        return GREEN
    if remaining >= 20:
        return AMBER
    return RED


def bar_layout(size: int) -> Tuple[int, int, int]:
    """(top bar y, bottom bar y, bar height) in pixels for a square icon."""
    if size < FRAME_MIN_SIZE:
        bar_h = round(size * 0.375)  # 6 px at 16, 9 px at 24: the icon fills its slot
        gap = 2 if size <= 20 else 3
    else:
        bar_h = round(size * 0.3)
        gap = max(2, round(size * 0.12))
    top = (size - (2 * bar_h + gap)) // 2
    return top, top + bar_h + gap, bar_h


def icon_margin(size: int) -> int:
    return 0 if size < FRAME_MIN_SIZE else 2


def dot_gap(size: int) -> int:
    """Space between the dots and the bars."""
    return max(1, bar_layout(size)[2] // 5)


def bars_x_range(size: int) -> Tuple[int, int]:
    """(left x, right x) of the bars, after the dot."""
    left = icon_margin(size) + bar_layout(size)[2] + dot_gap(size)
    return left, size - 1 - icon_margin(size)


def _draw_dot(draw: ImageDraw.ImageDraw, size: int, y_bar: int, bar_h: int, color: tuple) -> None:
    x0 = icon_margin(size)
    draw.ellipse([x0, y_bar, x0 + bar_h - 1, y_bar + bar_h - 1], fill=color)


def _draw_bar(draw: ImageDraw.ImageDraw, x0: int, x1: int, y0: int, height: int,
              remaining: Optional[float], highlight: bool, framed: bool) -> None:
    y1 = y0 + height - 1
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


def render_icon(claude_remaining: Optional[float], chatgpt_remaining: Optional[float],
                size: int = 32, highlight: bool = False) -> Image.Image:
    """RGBA icon of `size` x `size` pixels. `None` means "unknown"; `highlight` is the reset flash."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    top, bottom, bar_h = bar_layout(size)
    left, right = bars_x_range(size)
    framed = size >= FRAME_MIN_SIZE
    _draw_dot(draw, size, top, bar_h, DOT_CLAUDE)
    _draw_dot(draw, size, bottom, bar_h, DOT_CHATGPT)
    _draw_bar(draw, left, right, top, bar_h, claude_remaining, highlight, framed)
    _draw_bar(draw, left, right, bottom, bar_h, chatgpt_remaining, highlight, framed)
    return image
