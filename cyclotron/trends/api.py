"""trends: day-by-day figures per athlete and training breaks (D3 section 2; D2 sections 4, 9, 16).
Every function takes athlete_id first."""

from datetime import date

from cyclotron.trends import _aerobic, _breaks, _history, _store
from cyclotron.trends._breaks import BREAK_KINDS
from cyclotron.trends._progress import (
    best_effort_series,
    direction,
    durability_series,
    power_curve,
    vo2max_series,
    watts_at_z2_summary,
)

__all__ = ["BREAK_KINDS", "answer_break", "best_effort_series", "breaks", "clear_future_away_breaks", "day", "direction", "durability_series",
           "mark_break", "power_curve", "refresh_from", "series", "suggested_hr", "vo2max_series",
           "watts_at_z2_summary"]  # fmt: skip


def refresh_from(athlete_id: int, day: date | None, today: date | None = None) -> int:
    """Late information from a day (a new or relabelled activity, a health day, a break): every day from it is
    worked out again, plus today and any day without a row. Returns how many days were written."""
    return _store.update(athlete_id, day, today)


def day(athlete_id: int, on: date) -> dict | None:
    """One day's figures, or None when there is no row for it."""
    return _store.existing(athlete_id, on, on).get(on)


def series(athlete_id: int, start: date | None = None, end: date | None = None) -> list[dict]:
    """The stored days, oldest first."""
    return list(_store.existing(athlete_id, start, end).values())


def breaks(athlete_id: int) -> list[dict]:
    return _breaks.all_breaks(athlete_id)


def mark_break(athlete_id: int, start: date, end: date, kind: str, notes: str | None = None) -> None:
    """The athlete marks days as a break or illness; the figures from its end are worked out again."""
    _breaks.mark(athlete_id, start, end, kind, notes)
    _store.update(athlete_id, end)


def answer_break(athlete_id: int, break_id: int, kind: str, notes: str | None = None) -> None:
    _store.update(athlete_id, _breaks.answer(athlete_id, break_id, kind, notes))


def suggested_hr(athlete_id: int) -> int | None:
    """A set heart rate suggested from the athlete's Endurance minutes, or None too early (v1)."""
    return _aerobic.suggested_hr(_history.load(athlete_id))


def clear_future_away_breaks(athlete_id: int, from_date: date) -> int:
    """Remove future athlete-entered away dates from from_date onward (Start again)."""
    return _breaks.clear_future_away(athlete_id, from_date)
