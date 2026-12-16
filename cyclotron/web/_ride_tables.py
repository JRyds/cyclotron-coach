"""The Activity page's header figures, Stats, Zones, Power curve, Efforts and Laps tabs, worked into rows for the
templates. Display only: every figure is read from the stored bundle and the stored FIT parts, never worked out
again here, and none is a Garmin estimate (no calories, Training Effect, Body Battery)."""

from cyclotron.dataprofile import api as dataprofile
from cyclotron.science import api as science
from cyclotron.web import _ride_units as units

dec, clock = science.dec, science.clock
DURATIONS = {1: "1 s", 2: "2 s", 5: "5 s", 10: "10 s", 15: "15 s", 20: "20 s", 30: "30 s"}


def _dur(seconds: int) -> str:
    if seconds in DURATIONS:
        return DURATIONS[seconds]
    return f"{seconds // 3600} h" if seconds % 3600 == 0 else f"{seconds // 60} min"


def _fig(label: str, value, unit: str = "", places: int = 0) -> tuple[str, str] | None:
    if value is None:
        return None
    return label, f"{dec(value, places)} {unit}".strip() if not isinstance(value, str) else value


def _group(title: str, figures: list) -> dict | None:
    figures = [f for f in figures if f]
    return {"title": title, "figures": figures} if figures else None


def header(item: dict, bundle: dict | None) -> list[tuple[str, str, str]]:
    """Headline figures: (label, number, unit). Cycling: distance, time, speed, ascent, NP."""
    out = []
    if item.get("distance_m"):
        out.append(("Distance", dec(item["distance_m"] / 1000, 2), "km"))
    out.append(("Time", clock(item["timer_s"]) if item.get("timer_s") else "-", ""))
    if item.get("distance_m") and item.get("timer_s"):
        if item["sport"] in ("running", "walking", "hiking"):
            out.append(("Avg Pace", clock(item["timer_s"] / (item["distance_m"] / 1000)), "/km"))
        else:
            out.append(("Avg Speed", dec(item["distance_m"] / item["timer_s"] * 3.6, 1), "km/h"))
    if item.get("ascent_m") and not item.get("indoor"):
        out.append(("Total Ascent", dec(item["ascent_m"], 0), "m"))
    avg_hr = ((bundle or {}).get("session") or {}).get("avg_heart_rate_bpm")
    if avg_hr and item["sport"] not in ("cycling", "running", "walking", "hiking"):
        max_hr = ((bundle or {}).get("hr") or {}).get("max_hr_used_bpm")
        out.append(("Avg HR", units.hr_number(avg_hr, max_hr, str(round(avg_hr))), units.hr_unit(max_hr)))
    cycling = (bundle or {}).get("cycling") or {}
    np_w = cycling.get("np_w")
    if np_w:
        weight = cycling.get("weight_used_kg")
        out.append(("Normalised Power", units.number(np_w, weight, str(round(np_w))), units.unit(weight)))
    return out


def stats(item: dict, bundle: dict | None) -> tuple[list, list]:
    """(main groups, more groups) for the Stats tab."""
    if not bundle:
        return [], []
    s, c, hr = bundle["session"], bundle.get("cycling") or {}, bundle["hr"]
    best = {b["duration_s"]: b["watts"] for b in c.get("best_power", [])}
    energy = c.get("energy") or {}
    weight = c.get("weight_used_kg")  # dated weight on the ride day: W/kg alternatives, none without a weigh-in
    max_hr = hr.get("max_hr_used_bpm")  # the max HR in force on the ride day: the % of max alternative
    bpm = lambda label, v: (label, units.hr_text(v, max_hr)) if v is not None else None  # noqa: E731
    watts = lambda label, w: (label, units.watts_text(w, weight)) if w is not None else None  # noqa: E731
    balance = dataprofile.lr_balance(s.get("left_right_balance")) if c else None  # blank when not recorded (v1)
    main = [
        _group(
            "Power",
            [
                watts("Avg Power", s.get("avg_power_w")),
                watts("Max Power", s.get("max_power_w")),
                watts("Best 20 min", best.get(1200)),
                _fig(
                    "L/R Balance", f"{dec(balance['left'], 0)}% L / {dec(balance['right'], 0)}% R" if balance else None
                ),
                watts("Normalised Power", c.get("np_w")),
                _fig("Intensity Factor", c.get("intensity_factor"), "", 2),
                _fig("TSS", c.get("tss")),
                _fig("Work", c.get("kj"), "kJ"),
            ],
        ),
        _group(
            "Heart Rate",
            [
                bpm("Avg HR", s.get("avg_heart_rate_bpm")),
                bpm("Max HR", s.get("max_heart_rate_bpm")),
                _fig("5 s Peak HR", hr.get("max_hr_5s_bpm"), "bpm"),
            ],
        ),
        _group(
            "CycloTron",
            [
                _fig("FTP used", c.get("ftp_used_w"), "W"),
                _fig("Max HR used", hr.get("max_hr_used_bpm"), "bpm"),
                _fig("TRIMP", hr.get("trimp")),
                _fig("Variability Index", c.get("variability_index"), "", 2),
                _fig("Efficiency Factor", c.get("efficiency_factor"), "", 2),
                _fig("Heart Rate Drift", c.get("hr_drift_pct"), "%", 1),
                _fig("Time above FTP", clock(energy["above_ftp_s"]) if energy.get("above_ftp_s") else None),
                _fig("Work above FTP", energy.get("above_ftp_kj"), "kJ"),
            ],
        ),
        _group(
            "Timing & Distance",
            [
                _fig("Time", clock(item["timer_s"]) if item.get("timer_s") else None),
                _fig("Elapsed Time", clock(item["elapsed_s"]) if item.get("elapsed_s") else None),
                _fig("Distance", item.get("distance_m") and item["distance_m"] / 1000, "km", 2),
                _fig("Avg Speed", s.get("avg_speed_mps") and s["avg_speed_mps"] * 3.6, "km/h", 1),
                _fig("Max Speed", s.get("max_speed_mps") and s["max_speed_mps"] * 3.6, "km/h", 1),
            ],
        ),
        _group(
            "Elevation",
            []
            if item.get("indoor")
            else [_fig("Total Ascent", item.get("ascent_m"), "m"), _fig("Total Descent", item.get("descent_m"), "m")],
        ),
    ]
    given = item.get("input") or {}
    more = [
        _group("Cadence", [_fig("Avg Bike Cadence", s.get("avg_cadence"), "rpm"), _fig("Max Bike Cadence", s.get("max_cadence"), "rpm")]),
        _group("Temperature", [_fig("Avg Temperature", s.get("avg_temperature_c"), "°C"),
                               _fig("Min Temperature", s.get("min_temperature_c"), "°C"),
                               _fig("Max Temperature", s.get("max_temperature_c"), "°C")]),
        _group("Fuel & Fluid", [_fig("Food", item.get("food_kj"), "kJ"), _fig("Fluid", item.get("drink_ml"), "ml")]),
        _group("Self Evaluation", [_fig("RPE", given.get("rpe")), _fig("Feel", given.get("feel_name"))]),
    ]  # fmt: skip
    return [g for g in main if g], [g for g in more if g]


def _zone_rows(rows: list, names: tuple, css: str, unit: str) -> list[dict]:
    total = sum(r[3] for r in rows) or 1
    top = max((r[3] for r in rows), default=1) or 1
    out = []
    for n, lo, hi, secs in rows:
        if css == "z" and n in (0, 6):  # below Z1 and above max HR are not zones
            continue
        z = n if css == "pz" else n  # power zones are 1-7 as stored; heart rate 1-5
        rng = (
            f"{lo}-{hi} {unit}"
            if lo is not None and hi is not None
            else f"{hi if lo is None else lo}{'-' if lo is None else '+'} {unit}"
        )
        out.append(
            {
                "name": f"Zone {z}",
                "range": rng,
                "band": names[z - 1],
                "css": f"{css}{z}" if css == "pz" else f"z{z}",
                "width": round(secs / top * 100),
                "time": clock(secs),
                "pct": round(secs / total * 100),
            }
        )
    return out


def zones(bundle: dict | None) -> tuple[list, list]:
    if not bundle:
        return [], []
    hr = [r for r in bundle["hr"].get("hr_zones", []) if r[1] is not None or r[2] is not None]
    hr_rows = _zone_rows([r for r in bundle["hr"].get("hr_zones", [])], science.HR_NAMES, "z", "bpm") if hr else []
    power = (bundle.get("cycling") or {}).get("power_zones") or []
    power_rows = _zone_rows([r for r in power if r[0] >= 1], science.POWER_NAMES, "pz", "W") if power else []
    return hr_rows, power_rows


def curve(bundle: dict | None, weight: float | None, earlier: dict) -> list[dict]:
    """Best power per duration with the athlete's earlier bests (`earlier`: window -> seconds -> record)."""
    out = []
    for b in ((bundle or {}).get("cycling") or {}).get("best_power", []):
        sec = b["duration_s"]
        row = {"seconds": sec, "duration": _dur(sec), "watts": b["watts"],
               "wkg": dec(b["watts"] / weight, 2) if weight else "", "compare": {}}  # fmt: skip
        for window, table in earlier.items():
            rec = table.get(str(sec))
            row["compare"][window] = rec["watts"] if rec else None
        out.append(row)
    return out


def efforts(bundle: dict | None) -> dict:
    c = (bundle or {}).get("cycling") or {}
    weight = c.get("weight_used_kg")  # the dated weight in force on the ride day; blank kJ/kg without a weigh-in
    temps = {b["start_s"]: b.get("temperature_c") for b in c.get("steady_blocks", [])}  # a Z2 block is a steady block
    rows = [{"start_s": e["start_s"], "start": clock(e["start_s"]), "kind": e.get("kind", "CP effort").replace("_", " "), "duration_s": e["duration_s"],
             "duration": clock(e["duration_s"]), "climbed": round(e["climbed_m"]) if e.get("climbed_m") is not None else "", "power": round(e.get("avg_power_w") or e.get("avg_power") or 0),
             "pct_ftp": e.get("pct_ftp") if e.get("pct_ftp") is not None else "", "hr": e.get("avg_hr_bpm") or e.get("avg_hr"),
             "kj": round(e["kj_before"]) if e.get("kj_before") is not None else "",
             "kj_kg": dec(e["kj_before"] / weight, 2) if e.get("kj_before") is not None and weight else ""}
            for e in [*c.get("efforts", []), *c.get("cp_efforts", []), *c.get("matches", [])]
            if e.get("start_s") is not None and e.get("duration_s")]  # fmt: skip
    rows.sort(key=lambda r: r["start_s"])
    blocks = [{"start": clock(z["start_s"]), "time": clock(z["duration_s"]), "power": round(z["avg_power_w"]),
               "hr": round(z["avg_hr_bpm"]) if z.get("avg_hr_bpm") else "", "ef": z.get("ef") or "",
               "decoupling": z.get("decoupling_pct") if z.get("decoupling_pct") is not None else "",
               "temp": round(temps[z["start_s"]]) if temps.get(z["start_s"]) is not None else ""}
              for z in c.get("z2_blocks", [])]  # fmt: skip
    climbs = [{"start": clock(x["start_s"]), "time": clock(x["end_s"] - x["start_s"]), "gain": round(x["gain_m"]),
               "grade": x["grade_pct"], "length": dec(x["length_m"] / 1000, 1), "category": x.get("category") or "",
               "source": x.get("source", ""), "power": x.get("avg_power_w") or "",
               "pct_ftp": x["pct_ftp"] if x.get("pct_ftp") is not None else "", "hr": x.get("avg_hr_bpm") or ""}
              for x in c.get("climbs", [])]  # fmt: skip
    durability: dict = {}
    for d in c.get("durability", []):
        durability.setdefault(d["after_kj_per_kg"], {})[d["duration_s"]] = d["watts"]
    return {"breakdown": c.get("base"), "list": rows, "z2": blocks, "climbs": climbs, "durability": durability}


def laps(part: dict | None, item: dict, bundle: dict | None) -> dict:
    """Laps as stored. The Total row is the session's own figures (never added up here) and is left out when there
    is only one lap, which it would repeat."""
    rows = []
    weight = ((bundle or {}).get("cycling") or {}).get("weight_used_kg")
    max_hr = ((bundle or {}).get("hr") or {}).get("max_hr_used_bpm")
    for lap in (part or {}).get("laps_json") or []:
        t, d = lap.get("total_timer_time_s"), lap.get("total_distance_m")
        speed = lap.get("avg_speed_mps") or lap.get("enhanced_avg_speed_mps") or (d / t if d and t else None)
        rows.append([clock(t) if t else "", dec(d / 1000, 2) if d else "", dec(speed * 3.6, 1) if speed else "",
                     units.number(lap["avg_power_w"], weight, str(lap["avg_power_w"])) if lap.get("avg_power_w") else "",
                     units.hr_number(lap["avg_heart_rate_bpm"], max_hr, str(lap["avg_heart_rate_bpm"])) if lap.get("avg_heart_rate_bpm") else ""])  # fmt: skip
    s = (bundle or {}).get("session") or {}
    total = [clock(item["timer_s"]) if item.get("timer_s") else "",
             dec(item["distance_m"] / 1000, 2) if item.get("distance_m") else "",
             dec(item["distance_m"] / item["timer_s"] * 3.6, 1) if item.get("distance_m") and item.get("timer_s") else "",
             units.number(s["avg_power_w"], weight, str(s["avg_power_w"])) if s.get("avg_power_w") else "",
             units.hr_number(s["avg_heart_rate_bpm"], max_hr, str(s["avg_heart_rate_bpm"])) if s.get("avg_heart_rate_bpm") else ""]  # fmt: skip
    cols = [
        ("Time", ""),
        ("Distance", "km"),
        ("Avg Speed", "km/h"),
        ("Avg Power", units.unit(weight)),
        ("Avg HR", units.hr_unit(max_hr)),
    ]
    keep = [i for i in range(len(cols)) if any(r[i] for r in rows)]
    return {"rows": [[r[i] for i in keep] for r in rows], "columns": [cols[i] for i in keep],
            "total": [total[i] for i in keep] if len(rows) > 1 else None,
            "kind": "Interval" if (part or {}).get("has_workout") else "Lap"}  # fmt: skip


def devices(bundle: dict | None) -> list:
    return (bundle or {}).get("devices") or []


def execution(bundle: dict | None) -> dict | None:
    """How well a structured workout was followed: the stored score and its band, or ERG's completed share."""
    e = (bundle or {}).get("execution")
    if not e:
        return None
    if e.get("score_pct") is not None:
        band = science.score_band(e["score_pct"])
        return {
            "title": "Execution",
            "label": "Execution Score",
            "text": f"{round(e['score_pct'])}%" + (f" · {band}" if band else ""),
        }
    if e.get("completed_pct") is not None:
        return {"title": "Workout", "label": "Completed", "text": f"{round(e['completed_pct'])}%"}
    return None
