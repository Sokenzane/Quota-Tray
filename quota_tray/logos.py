"""Optional logos shown in the details window.

The project does not ship any logo (they belong to their owners). To show them, put two PNG
images with a transparent background named `claude.png` and `chatgpt.png` in a `logos` folder
inside the settings folder. Without them the details window just shows the names.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Optional

from PIL import Image

from . import paths

NAMES = ("claude", "chatgpt")


def normalize_logo(logo: Image.Image) -> Image.Image:
    """Crops transparent margins so every logo has the same visible size."""
    box = logo.getchannel("A").getbbox()
    return logo.crop(box) if box else logo


def load_logos(folders: Optional[Iterable[Path]] = None) -> Optional[Dict[str, Image.Image]]:
    """Logos from the first folder holding both images, otherwise None."""
    for folder in paths.logo_dirs() if folders is None else folders:
        loaded: Dict[str, Image.Image] = {}
        try:
            for name in NAMES:
                with Image.open(folder / f"{name}.png") as source:
                    loaded[name] = normalize_logo(source.convert("RGBA"))
        except (OSError, ValueError):
            continue
        return loaded
    return None
