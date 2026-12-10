"""Writing and reading trends_daily (v1 rule: today's row on every update; a past day only when late information
touches it, or when it has no row yet)."""

import json
from datetime import date, datetime, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.platform import api as platform
from cyclotron.trends import _aerobic, _breaks, _days, _history

JSON_COLUMNS = {"readings": "readings_json", "markers": "markers_json", "estimated_ftp": "estimated_ftp_json",
                "intensity": "intensity_json"}  # fmt: skip


def _row(r) -> dict:
    out = {k: r[k] for k in r.keys() if not k.endswith("_json")}
    for key, column in JSON_COLUMNS.items():
        out[key] = json.loads(r[column]) if r[column] is not None else None
    return out


def existing(athlete_id: int, start: date | None = None, end: date | None = None) -> dict[date, dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM trends_daily WHERE athlete_id = ? AND date BETWEEN ? AND ? ORDER BY date",
            (athlete_id, (start or date.min).isoformat(), (end or date.max).isoformat()),
        ).fetchall()
    return {date.fromisoformat(r["date"]): _row(r) for r in rows}


def _write(athlete_id: int, day: date, f: dict) -> None:
    values = {JSON_COLUMNS.get(k, k): (json.dumps(v) if k in JSON_COLUMNS and v is not None else v)
              for k, v in f.items()}  # fmt: skip
    cols = list(values)
    with platform.connect() as conn:
        conn.execute(
            f"INSERT INTO trends_daily (athlete_id, date, {', '.join(cols)}, built_utc) "
            f"VALUES (?, ?, {', '.join('?' * len(cols))}, ?) ON CONFLICT (athlete_id, date) DO UPDATE SET "
            f"{', '.join(f'{c} = excluded.{c}' for c in cols)}, built_utc = excluded.built_utc",
            (athlete_id, day.isoformat(), *values.values(), platform.utc_now()),
        )


def update(athlete_id: int, since: date | None = None, today: date | None = None) -> int:
    today = today or datetime.now(athletes.zone(athlete_id)).date()  # the athlete's own day, not the server's
    h = _history.load(athlete_id)
    if h.first_day is None:
        return 0
    rows = existing(athlete_id)
    breaks = _breaks.all_breaks(athlete_id)
    model = _days.fitness_model(h, today)
    written, day = 0, h.first_day
    while day <= today:
        if day == today or day not in rows or (since is not None and day >= since):
            settings = athletes.settings_on(athlete_id, day)
            max_hr = athletes.values_on(athlete_id, day).get("max_hr")
            set_hr = _aerobic.set_hr_on(settings.get("set_hr"), max_hr["value"] if max_hr else None)
            rows[day] = _days.figures(h, breaks, day, set_hr, rows, model)
            _write(athlete_id, day, rows[day])
            written += 1
        day += timedelta(days=1)
    _breaks.sync(athlete_id, h, rows)
    return written
