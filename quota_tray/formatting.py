"""Formatting of times, durations, forecasts and the tray tooltip."""
from __future__ import annotations

from datetime import datetime, tzinfo
from typing import Optional, Sequence

from .i18n import t, weekday_name
from .model import STALE_SECONDS, ProviderData, Window
from .pacing import CLOSE, ON_PACE, RUNS_OUT, SPENT, forecast

TOOLTIP_MAX = 127  # Windows truncates tray tooltips beyond this length


def fmt_percent(value: float) -> str:
    return t("pct", n=round(value))


def fmt_remaining(window: Window, now: float) -> str:
    """Remaining % of a window, with "~" when it is assumed after a reset rather than measured."""
    text = fmt_percent(window.remaining(now))
    return "~" + text if window.estimated(now) else text


def window_short(key: str) -> str:
    """Short window label for the tooltip: "5h" / "7d"."""
    return t("short." + key)


def window_long(key: str) -> str:
    """Window label for the details window: "5 hours" / "7 days"."""
    return t("window." + key)


def fmt_clock(epoch: float, now: float, tz: Optional[tzinfo] = None) -> str:
    """HH:MM for today, otherwise the weekday and HH:MM ("?" for a date that cannot be shown)."""
    try:
        moment = datetime.fromtimestamp(epoch, tz)
        today = datetime.fromtimestamp(now, tz).date()
    except (OverflowError, OSError, ValueError):
        return "?"
    hhmm = moment.strftime("%H:%M")
    if moment.date() == today:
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


def fmt_pace(window: Window, key: str, now: float, tz: Optional[tzinfo] = None) -> Optional[str]:
    """One-line forecast for the details window, or None when it is too early to tell."""
    pace = forecast(window, key, now)
    if pace is None:
        return None
    if pace.status == SPENT:
        return t("pace.spent")
    if pace.status == ON_PACE:
        return t("pace.on_pace", n=round(pace.left_at_reset or 0))
    if pace.status == CLOSE:
        return t("pace.close")
    if pace.status == RUNS_OUT and pace.runs_out_at is not None:
        return t("pace.runs_out_at", when=fmt_clock(pace.runs_out_at, now, tz))
    return t("pace.runs_out")


WARNING_SIGN = "⚠ "


def runs_out_early(data: ProviderData, now: float) -> bool:
    """True if, at the current pace, a window will run out before it resets."""
    for key, window in data.windows():
        pace = forecast(window, key, now)
        if pace is not None and pace.status == RUNS_OUT:
            return True
    return False


def provider_line(data: ProviderData, now: float, tz: Optional[tzinfo] = None, with_age: bool = True) -> str:
    """One tooltip line, e.g. "Claude 5h 72% (21:40) · 7d 61% (Mon 08:00)"."""
    if not data.has_data():
        return t("tooltip.no_data", name=data.name)
    parts = []
    for key, window in data.windows():
        text = f"{window_short(key)} {fmt_remaining(window, now)}"
        if window.resets_at is not None:
            text += f" ({fmt_clock(window.resets_at, now, tz)})"
        parts.append(text)
    line = (WARNING_SIGN if runs_out_early(data, now) else "") + f"{data.name} " + " · ".join(parts)
    age = data.age(now)
    if with_age and age is not None and age > STALE_SECONDS:
        line += f" [{fmt_age(age)}]"
    return line


def compact_line(data: ProviderData, now: float, tz: Optional[tzinfo] = None) -> str:
    """Shorter line: the limiting window only, e.g. "Claude 61% (Mon 08:00)"."""
    limiting = data.limiting(now)
    if limiting is None:
        return t("tooltip.no_data", name=data.name)
    _, window = limiting
    line = (WARNING_SIGN if runs_out_early(data, now) else "") + f"{data.name} {fmt_remaining(window, now)}"
    if window.resets_at is not None:
        line += f" ({fmt_clock(window.resets_at, now, tz)})"
    return line


def tooltip(providers: Sequence[ProviderData], now: float, tz: Optional[tzinfo] = None) -> str:
    """One line per provider, shortened step by step to fit Windows' 127 characters."""
    if not providers:
        return "Quota-Tray"
    for build in (lambda p: provider_line(p, now, tz), lambda p: provider_line(p, now, tz, with_age=False),
                  lambda p: compact_line(p, now, tz)):
        text = "\n".join(build(p) for p in providers)
        if len(text) <= TOOLTIP_MAX:
            return text
    return text[: TOOLTIP_MAX - 1] + "…"
