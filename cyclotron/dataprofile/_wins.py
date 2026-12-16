"""Recent wins worked out from stored cycling rides (draft section 2 items 12-15).

Kept inside dataprofile_days.profile_json and stripped before the coach package is built.
A win counts only when it beats an earlier stored ride (so the first import never creates a wall of records).
All wins from one ride are grouped onto a single row, newest first, within the last 90 days (layout choice).
"""

from datetime import date, timedelta

from cyclotron.science import api as science

WINS_WINDOW_DAYS = 90  # layout choice with no sports-science source (draft §15)
DECOUPLING_LIMIT_PCT = 5.0  # D2 section 6 (TrainingPeaks)
STEADY_MIN_S = 1200  # D2 section 6 (20 minutes)


def _dur_label(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} s"
    if seconds < 3600:
        return f"{seconds // 60} min"
    return f"{seconds // 3600} h"


def _time_label(seconds: float) -> str:
    total = round(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _power_wins(r: dict, earlier: list[dict], prior_all: dict[int, int]) -> list[str]:
    win_90 = r["day"] - timedelta(days=WINS_WINDOW_DAYS - 1)
    all_hits: list[tuple[int, int]] = []
    d90_hits: list[tuple[int, int]] = []
    for s in science.BEST_EFFORT_SECONDS:
        w = (r["best"].get(s) or {}).get("watts")
        if not w:
            continue
        prev_all = prior_all.get(s)
        if prev_all is not None and w > prev_all:
            all_hits.append((s, w))
            continue
        prev_90 = max(
            (
                (p["best"].get(s) or {}).get("watts") or 0
                for p in earlier
                if p["day"] >= win_90 and (p["best"].get(s) or {}).get("watts")
            ),
            default=0,
        )
        if prev_90 > 0 and w > prev_90:
            d90_hits.append((s, w))
    out: list[str] = []
    if all_hits:
        durs = ", ".join(_dur_label(s) for s, _ in all_hits)
        watts = ", ".join(f"{w} W" for _, w in all_hits)
        noun = "record" if len(all_hits) == 1 else "records"
        out.append(f"New all-time {durs} power {noun} ({watts})")
    if d90_hits:
        durs = ", ".join(_dur_label(s) for s, _ in d90_hits)
        watts = ", ".join(f"{w} W" for _, w in d90_hits)
        noun = "record" if len(d90_hits) == 1 else "records"
        out.append(f"New 90-day {durs} power {noun} ({watts})")
    return out


def _aerobic_wins(
    r: dict, prior_ef: float | None, prior_drift: float | None
) -> tuple[list[str], float | None, float | None]:
    out: list[str] = []
    blocks = [b for b in r["cycling"].get("z2_blocks", []) if b.get("ef") is not None]
    best_block = max(blocks, key=lambda b: b["ef"]) if blocks else None
    new_ef = prior_ef
    if best_block is not None:
        ef = float(best_block["ef"])
        if prior_ef is not None and ef > prior_ef:
            temp = best_block.get("temperature_c")
            temp_txt = f", {temp:.1f}°C" if temp is not None else ""
            out.append(f"Best Z2 block EF of this ride ({ef:.2f}{temp_txt})")
        new_ef = max(prior_ef, ef) if prior_ef is not None else ef

    new_drift = prior_drift
    drift = r["cycling"].get("hr_drift_pct")
    if r["kind"] == "endurance" and r["duration_s"] >= STEADY_MIN_S and drift is not None:
        drift_f = float(drift)
        if prior_drift is not None and drift_f < DECOUPLING_LIMIT_PCT and drift_f < prior_drift:
            out.append(f"Lowest steady-ride decoupling ({drift_f:.1f}%)")
        new_drift = min(prior_drift, drift_f) if prior_drift is not None else drift_f
    return out, new_ef, new_drift


def _durability_wins(r: dict, prior_dur: dict[tuple[int, int], int]) -> list[str]:
    out: list[str] = []
    valid_steps = set(science.DURABILITY_KJ_PER_KG)
    for row in r["cycling"].get("durability", []):
        step = int(row["after_kj_per_kg"])
        dur_s = int(row["duration_s"])
        watts = row.get("watts")
        if step not in valid_steps or dur_s not in (300, 1200) or not watts:
            continue
        key = (step, dur_s)
        prev = prior_dur.get(key)
        if prev is not None and watts > prev:
            out.append(f"Best {_dur_label(dur_s)} durability after {step} kJ/kg ({watts} W)")
        if prev is None or watts > prev:
            prior_dur[key] = watts
    return out


def recent_wins(rides: list[dict], today: date) -> list[dict]:
    """Grouped wins per ride over the last 90 days, newest first. Only cycling rides."""
    cycling = [r for r in rides if r["sport"] == "cycling" and r["day"] <= today]
    cutoff = today - timedelta(days=WINS_WINDOW_DAYS - 1)
    prior_all: dict[int, int] = {}
    prior_dur: dict[tuple[int, int], int] = {}
    prior_ef: float | None = None
    prior_drift: float | None = None
    max_time: float | None = None
    max_dist: float | None = None
    max_ascent: float | None = None
    earlier: list[dict] = []
    rows_by_id: dict[int, dict] = {}

    for r in cycling:
        items: list[str] = []
        items.extend(_power_wins(r, earlier, prior_all))
        aero_items, prior_ef, prior_drift = _aerobic_wins(r, prior_ef, prior_drift)
        items.extend(aero_items)
        items.extend(_durability_wins(r, prior_dur))

        dur_s = float(r.get("duration_s") or 0)
        dist_m = float(r.get("distance_m") or 0)
        asc_m = float(r.get("ascent_m") or 0)
        longest_parts: list[str] = []
        if max_dist is not None and dist_m > max_dist:
            longest_parts.append(f"{dist_m / 1000:.1f} km")
        if max_time is not None and dur_s > max_time:
            longest_parts.append(_time_label(dur_s))
        if longest_parts:
            items.append(f"Longest ride ({' · '.join(longest_parts)})")
        if max_ascent is not None and asc_m > max_ascent:
            items.append(f"Most climbing in a ride ({round(asc_m):,} m)")

        if items and r["day"] >= cutoff:
            existing = rows_by_id.get(r["id"])
            if existing:
                existing["items"].extend(items)
                existing["summary"] = " · ".join(existing["items"])
            else:
                rows_by_id[r["id"]] = {
                    "activity_id": r["id"],
                    "date": r["day"].isoformat(),
                    "name": r.get("name") or "Ride",
                    "items": items,
                    "summary": " · ".join(items),
                }

        # Update priors after evaluating this ride
        for s in science.BEST_EFFORT_SECONDS:
            w = (r["best"].get(s) or {}).get("watts")
            if w and (s not in prior_all or w > prior_all[s]):
                prior_all[s] = w
        if dur_s > 0:
            max_time = max(max_time, dur_s) if max_time is not None else dur_s
        if dist_m > 0:
            max_dist = max(max_dist, dist_m) if max_dist is not None else dist_m
        if asc_m > 0:
            max_ascent = max(max_ascent, asc_m) if max_ascent is not None else asc_m
        earlier.append(r)

    return sorted(rows_by_id.values(), key=lambda x: (x["date"], x["activity_id"]), reverse=True)
