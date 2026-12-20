"""Data model: quota windows and providers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Tuple

CLAUDE = "Claude"
CHATGPT = "ChatGPT"
GEMINI = "Gemini"
FIVE_HOUR = "five_hour"
SEVEN_DAY = "seven_day"
WINDOW_SECONDS = {FIVE_HOUR: 5 * 3600, SEVEN_DAY: 7 * 86400}

LOW_THRESHOLD = 10.0  # % remaining under which the "low" alert fires
STALE_SECONDS = 6 * 3600  # data older than this is flagged as outdated


@dataclass(frozen=True)
class Window:
    """One quota window (5 hours or 7 days)."""

    used_percent: float
    resets_at: Optional[float] = None  # Unix seconds
    measured_at: Optional[float] = None  # Unix seconds of this window's own reading, if known

    def estimated(self, now: float) -> bool:
        """True once the reset time has passed: the 100 % shown is then assumed, not measured
        (the quota may already have been used since, for example from another app)."""
        return self.resets_at is not None and now >= self.resets_at

    def remaining(self, now: float) -> float:
        """Remaining quota in %; 100 once the reset time has passed (see estimated())."""
        if self.resets_at is not None and now >= self.resets_at:
            return 100.0
        return max(0.0, min(100.0, 100.0 - self.used_percent))


@dataclass(frozen=True)
class ProviderData:
    """What is known about one provider's quota.

    `available` is False when the provider's source is not on this PC at all (for example the
    Gemini CLI is not installed): such a provider is hidden rather than shown as "no data".
    """

    name: str
    five_hour: Optional[Window] = None
    seven_day: Optional[Window] = None
    updated_at: Optional[float] = None  # Unix seconds of the latest data
    available: bool = True
    profile: Optional[str] = None  # cache identity, independent of the service shown in the menu

    @property
    def series_key(self) -> str:
        return f"{self.key}-{self.profile}" if self.profile else self.key

    @property
    def key(self) -> str:
        """Stable identifier, e.g. "claude" (used for settings, colours and logos)."""
        return self.name.lower()

    def windows(self) -> Iterator[Tuple[str, Window]]:
        """Known windows as (FIVE_HOUR | SEVEN_DAY, window)."""
        if self.five_hour is not None:
            yield FIVE_HOUR, self.five_hour
        if self.seven_day is not None:
            yield SEVEN_DAY, self.seven_day

    def has_data(self) -> bool:
        return self.five_hour is not None or self.seven_day is not None

    def age(self, now: float) -> Optional[float]:
        if self.updated_at is None:
            return None
        return max(0.0, now - self.updated_at)

    def icon_remaining(self, now: float) -> Optional[float]:
        """The limiting quota: the lowest of the two windows."""
        values = [window.remaining(now) for _, window in self.windows()]
        return min(values) if values else None

    def limiting(self, now: float) -> Optional[Tuple[str, Window]]:
        """The window that will limit you first, or None."""
        known = list(self.windows())
        return min(known, key=lambda item: item[1].remaining(now)) if known else None


@dataclass(frozen=True)
class Snapshot:
    """The latest data of every provider, in display order."""

    providers: Tuple[ProviderData, ...]

    def get(self, key: str) -> Optional[ProviderData]:
        return next((p for p in self.providers if p.key == key), None)
