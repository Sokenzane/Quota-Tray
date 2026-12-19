"""Regenerates the images of the repository from the icon code.

    py -3 tools/make_assets.py

Writes assets/quota-tray.ico (app icon), assets/logo.png (README logo) and
docs/icon-styles.png (preview of the icon styles). Nothing else is touched.
"""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quota_tray.icon import BADGE, BARS, IconItem, render_icon  # noqa: E402
from quota_tray.providers import color_of  # noqa: E402

ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def item(key, remaining, five=None, seven=None):
    return IconItem(key, color_of(key), remaining, remaining if five is None else five,
                    remaining if seven is None else seven)


# The app's own icon: the classic double bar with coloured dots.
LOGO_ITEMS = [item("claude", 82), item("chatgpt", 46)]
LOGO_STYLE = BARS


def chunky(items, size, scale, style):
    """The icon drawn at a small size, then enlarged without smoothing (keeps the pixel look)."""
    return render_icon(items, size, style).resize((size * scale, size * scale), Image.NEAREST)


def make_icon():
    base = chunky(LOGO_ITEMS, 64, 4, LOGO_STYLE)
    images = [base] + [render_icon(LOGO_ITEMS, s, LOGO_STYLE) for s in ICO_SIZES if s != 256]
    base.save(ROOT / "assets" / "quota-tray.ico", format="ICO", sizes=[(s, s) for s in ICO_SIZES],
              append_images=images[1:])
    base.save(ROOT / "assets" / "logo.png")


def make_preview():
    """Icon styles on a dark taskbar: enlarged, with the real 16 px icon below each one."""
    claude, chatgpt, gemini = item("claude", 72, 72, 61), item("chatgpt", 40, 40, 85), item("gemini", 9, 9, 55)
    columns = [
        ("Logo + percentage", [claude], BADGE),
        ("(next service)", [chatgpt], BADGE),
        ("(next service)", [gemini], BADGE),
        ("Double bar", [claude, chatgpt], BARS),
    ]
    cell, scale, pad, size = 150, 6, 16, 16
    sheet = Image.new("RGBA", (cell * len(columns), 170), (32, 32, 32, 255))
    draw = ImageDraw.Draw(sheet)
    for col, (label, items, style) in enumerate(columns):
        x = col * cell
        big = chunky(items, size, scale, style)
        sheet.alpha_composite(big, (x + (cell - big.width) // 2, pad))
        sheet.alpha_composite(render_icon(items, size, style), (x + (cell - size) // 2, pad + big.height + 10))
        draw.text((x + 10, 150), label, fill=(200, 205, 212, 255))
    sheet.convert("RGB").save(ROOT / "docs" / "icon-styles.png")


if __name__ == "__main__":
    make_icon()
    make_preview()
    print("assets/quota-tray.ico, assets/logo.png and docs/icon-styles.png written")
