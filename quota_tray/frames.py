"""Which providers the icon shows, and when it turns to the next ones."""
from __future__ import annotations

from typing import List, Optional, Sequence, TypeVar

from .icon import BADGE, MAX_ROWS

T = TypeVar("T")


def build_frames(items: Sequence[T], style: str) -> List[List[T]]:
    """Groups the providers into the frames the icon cycles through: one per frame with the
    badge, two per frame with the double bar."""
    if not items:
        return [[]]
    per_frame = 1 if style == BADGE else MAX_ROWS
    return [list(items[i:i + per_frame]) for i in range(0, len(items), per_frame)]


def pick_frame(frames: Sequence[Sequence[T]], now: float, seconds: float,
               focus: Optional[int] = None) -> int:
    """Index of the frame to show: the one holding `focus` (an item index) if given, else by time."""
    if focus is not None:
        count = 0
        for index, frame in enumerate(frames):
            count += len(frame)
            if focus < count:
                return index
    if len(frames) <= 1:
        return 0
    return int(now // max(1.0, seconds)) % len(frames)
