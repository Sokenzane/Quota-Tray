"""Fake data and test actions for `--demo`: try every state of the app without waiting.

Nothing here touches real data: the history is generated in memory and never written.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple

from .model import CHATGPT, CLAUDE, FIVE_HOUR, GEMINI, WINDOW_SECONDS, ProviderData, Window

FIVE = WINDOW_SECONDS[FIVE_HOUR]
HOUR = 3600


@dataclass
class FakeProvider:
    name: str
    five_used: float
    five_reset: float
    seven_used: float
    seven_reset: float
    has_data: bool = True

    def data(self, now: float) -> ProviderData:
        if not self.has_data:
            return ProviderData(self.name, updated_at=None)
        return ProviderData(self.name, Window(self.five_used, self.five_reset),
                            Window(self.seven_used, self.seven_reset), now)


class DemoState:
    """Fake quotas the demo menu can change at will."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock
        self.providers: Dict[str, FakeProvider] = {}
        self.reset_all()

    def reset_all(self) -> None:
        """Back to the starting picture: Claude resets 8 seconds from now."""
        now = self.clock()
        self.providers = {
            "claude": FakeProvider(CLAUDE, 28, now + 8, 39, now + 3 * 86400),
            "chatgpt": FakeProvider(CHATGPT, 60, now + HOUR, 15, now + 5 * 86400),
            "gemini": FakeProvider(GEMINI, 9, now + 2 * HOUR, 45, now + 4 * 86400),
        }

    def readers(self) -> List[Callable[[], ProviderData]]:
        return [lambda key=key: self.providers[key].data(self.clock()) for key in ("claude", "chatgpt", "gemini")]

    # ----- actions (each returns the provider's display name) -----

    def reset_soon(self, key: str, seconds: float = 3) -> str:
        """The 5-hour window is well used and resets in a few seconds: the app sees a real reset.

        75 % used stays above every low-quota threshold, so only the reset is announced."""
        fake = self.providers[key]
        fake.has_data, fake.five_used, fake.five_reset = True, 75, self.clock() + seconds
        return fake.name

    def low(self, key: str) -> str:
        """Under every low-quota threshold, with the reset an hour away."""
        fake = self.providers[key]
        fake.has_data, fake.five_used, fake.five_reset = True, 97, self.clock() + HOUR
        return fake.name

    def running_out(self, key: str) -> str:
        """80 % used after 2 hours of 5: the forecast says it runs out early (⚠)."""
        fake = self.providers[key]
        fake.has_data, fake.five_used, fake.five_reset = True, 80, self.clock() + 3 * HOUR
        return fake.name

    def full(self, key: str) -> str:
        fake = self.providers[key]
        fake.has_data, fake.five_used, fake.seven_used = True, 0, 0
        return fake.name

    def toggle_data(self, key: str) -> str:
        """No data at all (as before Claude Code is connected), or back."""
        fake = self.providers[key]
        fake.has_data = not fake.has_data
        return fake.name


def demo_history(now: float, step: float = 5 * 60) -> Dict[str, List[Tuple[float, float]]]:
    """24 hours of believable readings: each 5-hour window drains, then refills at its reset."""
    shapes = {"claude": (0.0, 0.85), "chatgpt": (1.7, 0.6), "gemini": (3.1, 0.95)}  # (phase in hours, depth)
    series: Dict[str, List[Tuple[float, float]]] = {}
    for key, (phase, depth) in shapes.items():
        points = []
        stamp = now - 24 * HOUR
        while stamp <= now:
            into = ((stamp - now) / HOUR + phase) % 5 / 5  # 0 at a reset, 1 just before the next
            wobble = 4 * math.sin(stamp / 1700)
            points.append((stamp, max(0.0, min(100.0, 100 - depth * 100 * into + wobble))))
            stamp += step
        series[key] = points
    return series
