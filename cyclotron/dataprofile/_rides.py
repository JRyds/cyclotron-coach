"""One entry per session from stored activities and bundles, as the data profile reads them."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis


def lr_balance(raw: int | None) -> dict | None:
    """Garmin's left_right_balance_100: percentage x 100 in the low 14 bits; bit 15 set means the right leg (v1)."""
    if raw is None:
        return None
    share = (raw & 0x3FFF) / 100
    left_pct = 100 - share if raw & 0x8000 else share
    return {"left": left_pct, "right": 100 - left_pct}


def rides(athlete_id: int, until: date | None = None) -> list[dict]:
    out = []
    items = activities.list(athlete_id, end=until.isoformat() if until else None)
    for item in sorted(items, key=lambda a: a["start_utc"]):
        given = activities.get_input(athlete_id, item["id"])
        kind = analysis.kind(athlete_id, item["id"])
        for b in analysis.bundle(athlete_id, item["id"]):
            if b.get("error"):
                continue
            s, c = b.get("session") or {}, b.get("cycling") or {}
            out.append({
                "id": item["id"], "day": date.fromisoformat(item["local_date"]), "sport": b["sport"],
                "name": item.get("name") or "Ride", "indoor": bool(b.get("indoor")),
                "duration_s": s.get("total_timer_time_s") or 0,
                "distance_m": item.get("distance_m") if item.get("distance_m") is not None else s.get("total_distance_m"),
                "ascent_m": item.get("ascent_m") if item.get("ascent_m") is not None else s.get("total_ascent_m"),
                "load": b["hr"].get("trimp"), "intent": given.get("label"), "kind": kind, "session": s,
                "cycling": c, "best": {p["duration_s"]: p for p in c.get("best_power", [])},
                "efforts": c.get("efforts", []) + c.get("cp_efforts", []) + c.get("matches", []),
            })  # fmt: skip
    return out
