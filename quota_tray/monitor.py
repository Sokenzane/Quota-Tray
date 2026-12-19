"""Polls both sources and detects quota resets and low quota."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Set, Tuple

from .model import LOW_THRESHOLD, ProviderData, Snapshot


@dataclass(frozen=True)
class Event:
    kind: str  # "reset" or "low"
    provider: str
    window: str  # FIVE_HOUR or SEVEN_DAY


class Monitor:
    def __init__(self, read_claude: Callable[[], ProviderData], read_chatgpt: Callable[[], ProviderData]):
        self._read_claude = read_claude
        self._read_chatgpt = read_chatgpt
        self._previous_poll: Optional[float] = None
        self._fired: Set[Tuple[str, str, str, float]] = set()

    def poll(self, now: float) -> Tuple[Snapshot, List[Event]]:
        """Reads both sources and returns the snapshot plus the events that just happened.

        A reset is reported only if its time was crossed while the app was running, and each
        reset or low-quota alert fires once per window.
        """
        snapshot = Snapshot(self._read_claude(), self._read_chatgpt())
        events: List[Event] = []
        for provider in snapshot.providers():
            for key, window in provider.windows():
                if window.resets_at is None:
                    continue
                crossed = self._previous_poll is not None and self._previous_poll < window.resets_at <= now
                if crossed and self._first_time(("reset", provider.name, key, window.resets_at)):
                    events.append(Event("reset", provider.name, key))
                if window.remaining(now) < LOW_THRESHOLD and self._first_time(
                        ("low", provider.name, key, window.resets_at)):
                    events.append(Event("low", provider.name, key))
        self._previous_poll = now
        return snapshot, events

    def _first_time(self, key: Tuple[str, str, str, float]) -> bool:
        if key in self._fired:
            return False
        self._fired.add(key)
        return True
