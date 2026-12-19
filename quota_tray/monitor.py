"""Polls every source and detects quota resets and low quota."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

from .model import LOW_THRESHOLD, ProviderData, Snapshot


@dataclass(frozen=True)
class Event:
    kind: str  # "reset" or "low"
    provider: str  # display name
    window: str  # FIVE_HOUR or SEVEN_DAY
    resets_at: Optional[float] = None


FORGET_AFTER_SECONDS = 8 * 86400  # alerts older than this are forgotten (keeps the memory small)


class Monitor:
    def __init__(self, readers: Sequence[Callable[[], ProviderData]], low_threshold: float = LOW_THRESHOLD):
        self._readers = list(readers)
        self.low_threshold = low_threshold
        self._previous_poll: Optional[float] = None
        self._fired: Set[Tuple[str, str, str, float]] = set()
        self._last: List[Optional[ProviderData]] = [None] * len(self._readers)
        self._known_resets: Dict[Tuple[str, str], float] = {}

    def poll(self, now: float) -> Tuple[Snapshot, List[Event]]:
        """Reads every source and returns the snapshot plus the events that just happened.

        A reset is reported only if its time was crossed while the app was running, and each
        reset or low-quota alert fires once per window.
        """
        snapshot = Snapshot(tuple(self._read(index, read) for index, read in enumerate(self._readers)))
        events: List[Event] = []
        # A reset may already have been replaced by the next one between two polls (after sleep,
        # or a slow source), or its window may be missing from this reading: the reset times seen
        # before count too.
        candidates: Dict[Tuple[str, str], Set[float]] = {}
        seen: Dict[Tuple[str, str], float] = {}
        displayed = {p.series_key: p.name for p in snapshot.providers}
        for provider in snapshot.providers:
            for key, window in provider.windows():
                if window.resets_at is None:
                    continue
                seen[(provider.series_key, key)] = window.resets_at
                candidates.setdefault((provider.series_key, key), set()).add(window.resets_at)
                if window.remaining(now) < self.low_threshold and self._first_time(
                        ("low", provider.series_key, key, window.resets_at)):
                    events.append(Event("low", provider.name, key, window.resets_at))
        for known, reset in self._known_resets.items():
            candidates.setdefault(known, set()).add(reset)
        for (series, key), resets in candidates.items():
            if series not in displayed:
                continue
            for reset in sorted(resets):
                crossed = self._previous_poll is not None and self._previous_poll < reset <= now
                if crossed and self._first_time(("reset", series, key, reset)):
                    events.append(Event("reset", displayed[series], key, reset))
        # Keep a missing window's reset until it has passed, then forget it.
        self._known_resets = {k: r for k, r in self._known_resets.items()
                              if k[0] in displayed and k not in seen and r > now}
        self._known_resets.update(seen)
        self._previous_poll = now
        self._fired = {item for item in self._fired if item[3] > now - FORGET_AFTER_SECONDS}
        return snapshot, events

    def _read(self, index: int, read: Callable[[], ProviderData]) -> ProviderData:
        """One source; if it fails, its previous reading is kept and the others are unaffected."""
        try:
            data = read()
        except Exception:
            data = self._last[index] or ProviderData(f"source-{index}", available=False)
        self._last[index] = data
        return data

    def _first_time(self, key: Tuple[str, str, str, float]) -> bool:
        if key in self._fired:
            return False
        self._fired.add(key)
        return True
