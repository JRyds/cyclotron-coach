"""Parts 1-4 of the data profile (v1 data_profile.py; D2 section 13, annex C.12): records, coverage, typical
rides per kind, aerobic trend. Worked out as they stood on a day, from rides up to it. Rides are grouped by what
their data shows, not the athlete's answer, and every ride counts (JP 11 Dec)."""

from datetime import date, timedelta
from statistics import median

from cyclotron.science import api as science

RECORD_SECONDS = science.BEST_EFFORT_SECONDS  # one list of durations (Part B 3)
WINDOWS = {"all": None, "90d": 90, "6w": 42}
TYPICAL_DAYS = 42
# A test the athlete names counts as a real effort at its durations (v1, extended to every D2 test, 11 Dec).
# Test lengths whose best effort counts as a test. The progression test has no set length (held as long as
# possible, D2 section 10), so it marks no fixed duration.
TEST_SECONDS = {"test_5min": (300,), "test_20min": (1200,), "test_8min": (480,), "test_ramp": (60,),
                "test_cp": (180, 420, 720)}  # fmt: skip


def records(rides: list[dict], today: date) -> dict:
    out: dict = {}
    for name, days in WINDOWS.items():
        since = today - timedelta(days=days - 1) if days else None
        table = {}
        for seconds in RECORD_SECONDS:
            best = None
            for r in rides:
                if (since and r["day"] < since) or r["day"] > today:
                    continue
                watts = (r["best"].get(seconds) or {}).get("watts")
                if watts and (best is None or watts > best["watts"]):
                    best = {"watts": watts, "date": r["day"].isoformat(), "activity_id": r["id"]}
            table[str(seconds)] = best
        out[name] = table
    return out


def real_effort(ride: dict, seconds: int) -> bool:
    """Up to 60 minutes a record is real when at least half of it falls inside an effort the app found, or the
    ride was a test of that length; from 2 hours, riding that long is the effort."""
    if seconds >= 7200:
        return ride["duration_s"] >= seconds
    if seconds in TEST_SECONDS.get(ride["intent"], ()):
        return True
    best = ride["best"].get(seconds)
    if best is None:
        return False
    start, end = best["start_s"], best["start_s"] + seconds
    overlap = 0
    for e in ride["efforts"]:
        if seconds >= 60 and e.get("kind") == "sprint":
            continue
        overlap += max(0, min(e["start_s"] + e["duration_s"], end) - max(e["start_s"], start))
    return overlap >= 0.5 * seconds


def coverage(rides: list[dict], best: dict) -> list[dict]:
    out = []
    for seconds in RECORD_SECONDS:
        record = best["all"].get(str(seconds))
        real = [r for r in rides if r["best"].get(seconds) and real_effort(r, seconds)]
        top = max(real, key=lambda r: r["best"][seconds]["watts"], default=None)
        item = {"seconds": seconds, "record": record["watts"] if record else None, "real_effort": top is not None}
        if top:
            item["best_real"] = {"watts": top["best"][seconds]["watts"], "date": top["day"].isoformat()}
        if not record:
            item["note"] = "nothing on record"
        elif not top:
            item["note"] = "record is not from a real effort at this duration"
        out.append(item)
    return out


def _mid(values):
    values = [v for v in values if v]
    return round(median(values)) if values else None


def typical(rides: list[dict], today: date, kind_names: dict) -> list[dict]:
    """Rides of the last 6 weeks by the kind their data shows, indoor and outdoor apart."""
    since = today - timedelta(days=TYPICAL_DAYS - 1)
    groups: dict[tuple, list[dict]] = {}
    for r in rides:
        if r["sport"] != "cycling" or not since <= r["day"] <= today:
            continue
        groups.setdefault((r["kind"] or "unknown", r["indoor"]), []).append(r)
    out = []
    for (kind, indoor), items in sorted(groups.items()):
        ifs = [round(r["cycling"]["intensity_factor"], 2) for r in items if r["cycling"].get("intensity_factor")]
        out.append({
            "kind": kind, "kind_name": kind_names.get(kind, kind), "indoor": indoor, "rides": len(items),
            "per_week": round(len(items) / (TYPICAL_DAYS / 7), 1),
            "duration_min": _mid([round(r["duration_s"] / 60) for r in items]),
            "np": _mid([r["cycling"].get("np_w") for r in items]), "if": round(median(ifs), 2) if ifs else None,
            "avg_hr": _mid([r["session"].get("avg_heart_rate_bpm") for r in items]),
            "cadence": _mid([r["session"].get("avg_cadence") for r in items]),
        })  # fmt: skip
    return out


def aerobic(rides: list[dict], today: date, trend_day: dict | None, durability: list[dict]) -> dict:
    """Rides the data shows were steady: EF the last 6 weeks against the 6 before, drift the last 6 weeks,
    each with how many rides it rests on; EF per Power Z2 block; watts at set HR; latest durability."""
    group = [r for r in rides if r["sport"] == "cycling" and r["kind"] == "endurance"]
    recent = [r for r in group if today - timedelta(days=41) <= r["day"] <= today]
    before = [r for r in group if today - timedelta(days=83) <= r["day"] < today - timedelta(days=41)]

    def mid(items, key):
        values = [r["cycling"].get(key) for r in items if r["cycling"].get(key) is not None]
        return (round(median(values), 2) if values else None), len(values)

    ef6, ef6_n = mid(recent, "efficiency_factor")
    ef_prev, ef_prev_n = mid(before, "efficiency_factor")
    drift, drift_n = mid(recent, "hr_drift_pct")
    blocks = [b["ef"] for r in recent for b in r["cycling"].get("z2_blocks", []) if b.get("ef")]
    trend_day = trend_day or {}
    return {
        "set_hr": trend_day.get("set_hr"), "watts_at_set_hr": trend_day.get("watts_at_set_hr"),
        "endurance_rides_6w": len(recent), "indoor_6w": sum(1 for r in recent if r["indoor"]),
        "ef_6w": ef6, "ef_6w_n": ef6_n, "ef_prev_6w": ef_prev, "ef_prev_6w_n": ef_prev_n,
        "drift_6w": drift, "drift_6w_n": drift_n,
        "z2_block_ef_6w": round(median(blocks), 2) if blocks else None, "z2_blocks_6w_n": len(blocks),
        "durability_latest": durability[-1] if durability else None,
    }  # fmt: skip
