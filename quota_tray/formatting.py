"""Formatting of times, durations and the tray tooltip."""
from __future__ import annotations

from datetime import datetime, tzinfo
from typing import Optional

from .i18n import t, weekday_name
from .model import STALE_SECONDS, ProviderData, Snapshot

TOOLTIP_MAX = 127  # Windows truncates tray tooltips beyond this length


def fmt_percent(value: float) -> str:
    return t("pct", n=round(value))


def window_short(key: str) -> str:
    """Short window label for the tooltip: "5h" / "7d"."""
    return t("short." + key)


def window_long(key: str) -> str:
    """Window label for the details window: "5 hours" / "7 days"."""
    return t("window." + key)


def fmt_clock(epoch: float, now: float, tz: Optional[tzinfo] = None) -> str:
    """HH:MM for today, otherwise the weekday and HH:MM."""
    moment = datetime.fromtimestamp(epoch, tz)
    hhmm = moment.strftime("%H:%M")
    if moment.date() == datetime.fromtimestamp(now, tz).date():
        return hhmm
    return f"{weekday_name(moment.weekday())} {hhmm}"


def fmt_duration(seconds: float) -> str:
    minutes = max(0, int(seconds)) // 60
    if minutes < 1:
        return t("duration.under_minute")
    if minutes < 60:
        return t("duration.minutes", n=minutes)
    hours, rest = divmod(minutes, 60)
    if hours < 24:
        return t("duration.hours", hours=hours, minutes=rest)
    days, hours = divmod(hours, 24)
    return t("duration.days", days=days, hours=hours)


def fmt_age(seconds: Optional[float]) -> str:
    if seconds is None:
        return t("age.unknown")
    if seconds < 60:
        return t("age.now")
    minutes = int(seconds // 60)
    if minutes < 60:
        return t("age.minutes", n=minutes)
    hours = minutes // 60
    if hours < 24:
        return t("age.hours", n=hours)
    return t("age.days", n=hours // 24)


def provider_line(data: ProviderData, now: float, tz: Optional[tzinfo] = None, with_age: bool = True) -> str:
    """One tooltip line, e.g. "Claude 5h 72% (21:40) · 7d 61% (Mon 08:00)"."""
    if not data.has_data():
        return t("tooltip.no_data", name=data.name)
    parts = []
    for key, window in data.windows():
        text = f"{window_short(key)} {fmt_percent(window.remaining(now))}"
        if window.resets_at is not None:
            text += f" ({fmt_clock(window.resets_at, now, tz)})"
        parts.append(text)
    line = f"{data.name} " + " · ".join(parts)
    age = data.age(now)
    if with_age and age is not None and age > STALE_SECONDS:
        line += f" [{fmt_age(age)}]"
    return line


def tooltip(snapshot: Snapshot, now: float, tz: Optional[tzinfo] = None) -> str:
    """Two-line tooltip, shortened if needed to fit Windows' 127 characters."""
    text = "\n".join(provider_line(p, now, tz) for p in snapshot.providers())
    if len(text) > TOOLTIP_MAX:
        text = "\n".join(provider_line(p, now, tz, with_age=False) for p in snapshot.providers())
    if len(text) > TOOLTIP_MAX:
        text = text[: TOOLTIP_MAX - 1] + "…"
    return text
