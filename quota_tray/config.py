"""User settings, saved as JSON in the data folder."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from typing import List

from . import paths
from .icon import BADGE, BARS
from .providers import KEYS

LANGUAGE_CHOICES = ("auto", "en", "fr")
STYLE_CHOICES = (BADGE, BARS)
ROTATE_CHOICES = (3, 5, 10)
LOW_ALERT_CHOICES = (5, 10, 20)


@dataclass
class Config:
    sound: bool = True
    notifications: bool = True
    language: str = "auto"  # "auto" follows the Windows display language
    icon_style: str = BADGE  # BADGE: logo + value, one provider at a time; BARS: double bar
    rotate_seconds: int = 5
    separate_icons: bool = False  # one tray icon per provider instead of one rotating icon
    low_alert: int = 10  # % left under which the "low quota" sound and notification come
    warn_threshold: int = 50  # colours: amber at this % left and below...
    critical_threshold: int = 20  # ...red under this one
    follow_active: bool = True  # show the provider whose tool is in the foreground
    history: bool = True  # keep a local history for the charts in the details window
    hidden_providers: List[str] = field(default_factory=list)
    order: List[str] = field(default_factory=lambda: list(KEYS))

    def is_shown(self, key: str) -> bool:
        return key not in self.hidden_providers

    def toggle_provider(self, key: str) -> None:
        if key in self.hidden_providers:
            self.hidden_providers.remove(key)
        else:
            self.hidden_providers.append(key)

    def ordered(self) -> List[str]:
        """Every provider key, in the user's order (unknown entries dropped, new ones appended)."""
        known = [key for key in self.order if key in KEYS]
        return known + [key for key in KEYS if key not in known]

    @classmethod
    def load(cls) -> "Config":
        """Settings from disk; anything missing or invalid falls back to the default."""
        try:
            data = json.loads(paths.config_file().read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return cls()
        except (OSError, ValueError):
            return cls()
        default = cls()

        def pick(name: str, choices: tuple) -> object:
            value = data.get(name, getattr(default, name))
            return value if value in choices else getattr(default, name)

        def keys(name: str) -> List[str]:
            value = data.get(name)
            if not isinstance(value, list):
                return list(getattr(default, name))
            return list(dict.fromkeys(key for key in value if isinstance(key, str) and key in KEYS))  # no repeats

        def flag(name: str) -> bool:
            value = data.get(name, getattr(default, name))
            return value if isinstance(value, bool) else getattr(default, name)  # "false" is not False

        warn, critical = data.get("warn_threshold", 50), data.get("critical_threshold", 20)
        if not (isinstance(warn, int) and isinstance(critical, int) and 0 < critical < warn < 100):
            warn, critical = 50, 20
        return cls(sound=flag("sound"), notifications=flag("notifications"),
                   language=pick("language", LANGUAGE_CHOICES), icon_style=pick("icon_style", STYLE_CHOICES),
                   rotate_seconds=pick("rotate_seconds", ROTATE_CHOICES), separate_icons=flag("separate_icons"),
                   low_alert=pick("low_alert", LOW_ALERT_CHOICES),
                   warn_threshold=warn, critical_threshold=critical,
                   follow_active=flag("follow_active"), history=flag("history"),
                   hidden_providers=keys("hidden_providers"), order=keys("order") or list(KEYS))

    def save(self) -> None:
        """Atomic write: an interrupted save never leaves a half-written file (which would reset everything)."""
        target = paths.config_file()
        temp = target.with_suffix(".tmp")
        try:
            paths.data_dir().mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
            os.replace(temp, target)
        except OSError:
            try:
                temp.unlink()
            except OSError:
                pass
