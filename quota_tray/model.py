"""Data model: quota windows and providers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Tuple

CLAUDE = "Claude"
CHATGPT = "ChatGPT"
FIVE_HOUR = "five_hour"
SEVEN_DAY = "seven_day"

LOW_THRESHOLD = 10.0  # % remaining under which the "low" sound plays
STALE_SECONDS = 6 * 3600  # data older than this is flagged as outdated


@dataclass(frozen=True)
class Window:
    """One quota window (5 hours or 7 days)."""

    used_percent: float
    resets_at: Optional[float] = None  # Unix seconds

    def remaining(self, now: float) -> float:
        """Remaining quota in %; 100 once the reset time has passed."""
        if self.resets_at is not None and now >= self.resets_at:
            return 100.0
        return max(0.0, min(100.0, 100.0 - self.used_percent))


@dataclass(frozen=True)
class ProviderData:
    """What is known about one provider's quota."""

    name: str
    five_hour: Optional[Window] = None
    seven_day: Optional[Window] = None
    updated_at: Optional[float] = None  # Unix seconds of the latest data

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


@dataclass(frozen=True)
class Snapshot:
    claude: ProviderData
    chatgpt: ProviderData

    def providers(self) -> Tuple[ProviderData, ProviderData]:
        return (self.claude, self.chatgpt)
