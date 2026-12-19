"""Forecast: at the current rate, will a window run out before it resets?"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .model import WINDOW_SECONDS, Window

ON_PACE = "on_pace"  # comfortably within the window
CLOSE = "close"  # should just fit
RUNS_OUT = "runs_out"  # will run out before the reset
SPENT = "spent"  # nothing left


@dataclass(frozen=True)
class Pace:
    status: str
    left_at_reset: Optional[float] = None  # projected % left when the window resets
    runs_out_at: Optional[float] = None  # Unix seconds


def forecast(window: Window, key: str, now: float) -> Optional[Pace]:
    """Projection from the share used so far and the time elapsed, or None when too early to tell."""
    used = max(0.0, min(100.0, window.used_percent))
    period = WINDOW_SECONDS.get(key)
    if window.resets_at is None or period is None or window.resets_at <= now:
        return None
    if used >= 100:
        return Pace(SPENT, 0.0, now)
    start = window.resets_at - period
    elapsed = now - start
    if elapsed < max(60, period * 0.01) or used <= 0:
        return None  # too early (or nothing used yet): a forecast would be noise
    projected = used * period / elapsed
    if projected <= 90:
        return Pace(ON_PACE, 100 - projected)
    if used < 5:
        return None
    if projected <= 100:
        return Pace(CLOSE, 100 - projected)
    runs_out = start + elapsed * 100 / used
    return Pace(RUNS_OUT, 0.0, runs_out if now < runs_out < window.resets_at else None)
