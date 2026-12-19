"""Turns the provider marks in assets/providers/*.svg into the masks the app draws with.

    py -3 -m pip install cairosvg
    py -3 tools/make_provider_masks.py

Each SVG becomes quota_tray/assets/<name>.png: a 128 x 128 white shape on a transparent
background (only its transparency is used; the app tints it). Run it again after adding or
changing an SVG. cairosvg is only needed here, not by the app.
"""
from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "assets" / "providers"
TARGET = ROOT / "quota_tray" / "assets"
SIZE = 128


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for svg in sorted(SOURCE.glob("*.svg")):
        png = cairosvg.svg2png(url=str(svg), output_width=SIZE, output_height=SIZE)
        with Image.open(BytesIO(png)) as rendered:
            alpha = rendered.convert("RGBA").getchannel("A")
        mask = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 0))
        mask.putalpha(alpha)
        mask.save(TARGET / f"{svg.stem}.png")  # no text chunks, no metadata
        print(f"quota_tray/assets/{svg.stem}.png")


if __name__ == "__main__":
    main()
