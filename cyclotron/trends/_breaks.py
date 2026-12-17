"""Training breaks (v1 trends.py; D2 section 16): 14 days or more without an activity, or a run of days with the
7-day load under half the usual. Overlapping or touching ones join. The kind stays blank until the athlete answers.
v2 adds illness as a kind: D4's action card marks days as a break or illness."""

from datetime import date, timedelta

from cyclotron.platform import api as platform
from cyclotron.trends._history import History

GAP_DAYS = 14
LOW_WEEK_SHARE = 0.5
LOAD_DAYS = 7
BREAK_KINDS = ("easy_week", "training_break", "illness", "other")


def found(h: History, rows: dict[date, dict]) -> list[tuple[date, date]]:
    spans: list[tuple[date, date]] = []
    for before, after in zip(h.activity_days, h.activity_days[1:], strict=False):
        if (after - before).days - 1 >= GAP_DAYS:
            spans.append((before + timedelta(days=1), after - timedelta(days=1)))
    run_start = None
    for day in sorted(rows):
        r = rows[day]
        low = r["usual_load"] and r["load_7d"] < LOW_WEEK_SHARE * r["usual_load"]
        if low and run_start is None:
            run_start = day
        if not low and run_start is not None:
            spans.append((run_start - timedelta(days=LOAD_DAYS - 1), day - timedelta(days=1)))
            run_start = None
    if run_start is not None:
        spans.append((run_start - timedelta(days=LOAD_DAYS - 1), max(rows)))
    merged: list[tuple[date, date]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1] + timedelta(days=1):
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def all_breaks(athlete_id: int) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute("SELECT * FROM trends_breaks WHERE athlete_id = ? ORDER BY start_date", (athlete_id,))
        return [dict(r) for r in rows]


def sync(athlete_id: int, h: History, rows: dict) -> None:
    """Bring the app's breaks in line with the data. An answered break keeps its answer; an unanswered one the data
    no longer shows (a late activity filled the gap) is removed. The athlete's own are left alone."""
    mine = [b for b in all_breaks(athlete_id) if b["found_by"] == "cyclotron"]
    taken: set[int] = set()
    with platform.connect() as conn:
        for start, end in found(h, rows):
            match = next((b for b in mine if b["id"] not in taken and date.fromisoformat(b["start_date"]) <= end
                          and date.fromisoformat(b["end_date"]) >= start), None)  # fmt: skip
            if match:
                taken.add(match["id"])
                conn.execute("UPDATE trends_breaks SET start_date = ?, end_date = ? WHERE id = ?",
                             (start.isoformat(), end.isoformat(), match["id"]))  # fmt: skip
            elif not conn.execute("SELECT 1 FROM trends_breaks WHERE athlete_id = ? AND start_date = ?",
                                  (athlete_id, start.isoformat())).fetchone():  # fmt: skip
                conn.execute(
                    "INSERT INTO trends_breaks (athlete_id, start_date, end_date, found_by, created_utc) "
                    "VALUES (?, ?, ?, 'cyclotron', ?)",
                    (athlete_id, start.isoformat(), end.isoformat(), platform.utc_now()),
                )
        for b in mine:
            if b["id"] not in taken and b["kind"] is None:
                conn.execute("DELETE FROM trends_breaks WHERE id = ?", (b["id"],))


def mark(athlete_id: int, start: date, end: date, kind: str, notes: str | None = None) -> None:
    if kind not in BREAK_KINDS:
        raise ValueError(f"unknown kind {kind}")
    if end < start:
        raise ValueError("the break ends before it starts")
    now = platform.utc_now()
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO trends_breaks (athlete_id, start_date, end_date, found_by, kind, notes, answered_utc, "
            "created_utc) VALUES (?, ?, ?, 'athlete', ?, ?, ?, ?)",
            (athlete_id, start.isoformat(), end.isoformat(), kind, notes, now, now),
        )


def answer(athlete_id: int, break_id: int, kind: str, notes: str | None = None) -> date:
    """The athlete says what a found break was. Returns its end, from which the figures are worked out again."""
    if kind not in BREAK_KINDS:
        raise ValueError(f"unknown kind {kind}")
    with platform.connect() as conn:
        row = conn.execute("SELECT end_date FROM trends_breaks WHERE id = ? AND athlete_id = ?",
                           (break_id, athlete_id)).fetchone()  # fmt: skip
        if row is None:
            raise LookupError("No such break for this athlete")
        conn.execute("UPDATE trends_breaks SET kind = ?, notes = ?, answered_utc = ? WHERE id = ?",
                     (kind, notes, platform.utc_now(), break_id))  # fmt: skip
    return date.fromisoformat(row["end_date"])


def clear_future_away(athlete_id: int, from_date: date) -> int:
    """Delete athlete-entered future away ranges starting on or after from_date (Start again)."""
    with platform.connect() as conn:
        cur = conn.execute(
            "DELETE FROM trends_breaks WHERE athlete_id = ? AND found_by = 'athlete' AND start_date >= ?",
            (athlete_id, from_date.isoformat()),
        )
        return cur.rowcount
