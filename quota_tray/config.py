"""User settings, saved as JSON in the data folder."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from . import paths

LANGUAGE_CHOICES = ("auto", "en", "fr")


@dataclass
class Config:
    sound: bool = True
    language: str = "auto"  # "auto" follows the Windows display language

    @classmethod
    def load(cls) -> "Config":
        """Settings from disk; anything missing or invalid falls back to the default."""
        try:
            data = json.loads(paths.config_file().read_text(encoding="utf-8"))
            language = data.get("language", "auto")
            return cls(sound=bool(data.get("sound", True)),
                       language=language if language in LANGUAGE_CHOICES else "auto")
        except (OSError, ValueError, AttributeError):
            return cls()

    def save(self) -> None:
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            paths.config_file().write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            pass
