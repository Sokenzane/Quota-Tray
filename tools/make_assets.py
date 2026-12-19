"""Regenerates the images of the repository from the icon code.

    py -3 tools/make_assets.py

Writes assets/quota-tray.ico (app icon), assets/logo.png (README logo) and
docs/icon-states.png (preview of the icon in its different states). Nothing else is touched.
"""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quota_tray.icon import render_icon  # noqa: E402

ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
LOGO_STATE = (82, 46)  # what the logo shows: a healthy Claude bar and a half-used ChatGPT bar


def chunky(claude, chatgpt, size, scale):
    """The icon drawn at a small size, then enlarged without smoothing (keeps the pixel look)."""
    return render_icon(claude, chatgpt, size).resize((size * scale, size * scale), Image.NEAREST)


def make_icon():
    base = chunky(*LOGO_STATE, 64, 4)
    images = [base] + [render_icon(*LOGO_STATE, s) for s in ICO_SIZES if s != 256]
    images[0].save(ROOT / "assets" / "quota-tray.ico", format="ICO", sizes=[(s, s) for s in ICO_SIZES],
                   append_images=images[1:])
    base.save(ROOT / "assets" / "logo.png")


def make_preview():
    """Icon states on a dark and a light taskbar, at the real tray size (16 px) and enlarged."""
    states = [("Plenty left", 90, 85), ("Using it", 55, 40), ("Getting low", 25, 12), ("Almost out", 6, 3),
              ("No data", None, None)]
    cell, scale, pad = 150, 6, 18
    width, height = cell * len(states), 310
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for row, (bg, fg) in enumerate([((32, 32, 32, 255), (200, 205, 212, 255)),
                                    ((243, 243, 243, 255), (60, 64, 70, 255))]):
        top = row * 160
        draw.rectangle([0, top, width, top + 149], fill=bg)
        for col, (label, claude, chatgpt) in enumerate(states):
            x = col * cell
            icon = chunky(claude, chatgpt, 16, scale)
            sheet.alpha_composite(icon, (x + (cell - icon.width) // 2, top + pad))
            real = render_icon(claude, chatgpt, 16)
            sheet.alpha_composite(real, (x + (cell - 16) // 2, top + pad + icon.height + 10))
            draw.text((x + 10, top + 130), label, fill=fg)
    sheet.convert("RGB").save(ROOT / "docs" / "icon-states.png")


if __name__ == "__main__":
    make_icon()
    make_preview()
    print("assets/quota-tray.ico, assets/logo.png and docs/icon-states.png written")
