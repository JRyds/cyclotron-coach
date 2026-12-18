"""Curated parametric cycling session library (docs/d2/training-blocks-and-library.md §2).

15 standard cycling session archetypes with L1-L4 progression ladders, ERG vs non-ERG (>= 180 s)
variants, and deterministic compilation into valid <workout> dicts.
"""

from cyclotron.calendar._check_steps import check_workout


def _step(stype: str, secs: int, low: int | None = None, high: int | None = None) -> dict:
    out: dict = {"item": "step", "type": stype, "duration_kind": "time", "duration_s": int(secs)}
    if low is not None and high is not None:
        out["target"] = {"kind": "power_pct_ftp", "low_pct": low, "high_pct": high}
    return out


def _rep(count: int, *steps: dict) -> dict:
    return {"item": "repeat", "count": count, "steps": list(steps)}


def _wrap(main: list[dict], main_s: int, target_min: int | None, erg_on: bool) -> list[dict]:
    """Wrap main-set items with warmup and cooldown sized to target_min (respecting >= 180 s non-ERG)."""
    floor = 180 if not erg_on else 300
    if target_min is None:
        wu = cd = 600
    else:
        rem = max(0, target_min * 60 - main_s)
        half = (rem // 2 // 60) * 60
        wu = max(floor, min(1200, half)) if rem >= 2 * floor else floor
        cd = max(floor, min(900, rem - wu)) if rem >= 2 * floor else floor
    return [_step("warmup", wu, 50, 62), *main, _step("cooldown", cd, 48, 58)]


def _steady(mins: int, low: int, high: int, intent: str, erg_on: bool) -> list[dict]:
    total_s = max(180 if not erg_on else 600, mins * 60)
    if total_s <= 1800 or intent == "easy":  # <= 30 min or Z1 recovery spin stays a single steady step
        return [_step("active", total_s, low, high)]
    wu = 600 if total_s >= 3600 else 300
    cd = 600 if total_s >= 3600 else 300
    return [_step("warmup", wu, 50, 60), _step("active", total_s - wu - cd, low, high), _step("cooldown", cd, 48, 58)]


def _blocks(
    reps: int, work_m: int, rec_m: int, low: int, high: int, target_min: int | None, erg_on: bool
) -> list[dict]:
    main = [_rep(reps, _step("active", work_m * 60, low, high), _step("recover", rec_m * 60, 50, 60))]
    return _wrap(main, reps * (work_m + rec_m) * 60, target_min, erg_on)


ARCHETYPES: dict[str, dict] = {
    "recovery_spin": {"name": "Easy Recovery Spin", "intent": "easy", "phases": "all,deload", "erg_only": False},
    "endurance": {
        "name": "Steady Endurance",
        "intent": "steady",
        "phases": "base,build,maintenance",
        "erg_only": False,
    },
    "endurance_long": {
        "name": "Long Aerobic Ride",
        "intent": "steady",
        "phases": "base,build,specificity",
        "erg_only": False,
    },
    "durability_late_tempo": {
        "name": "Endurance + Late Tempo",
        "intent": "steady",
        "phases": "build,specificity",
        "erg_only": False,
    },
    "tempo_blocks": {"name": "Tempo Blocks", "intent": "steady", "phases": "base,build", "erg_only": False},
    "sweet_spot": {"name": "Sweet Spot Intervals", "intent": "steady", "phases": "base,build", "erg_only": False},
    "threshold_cruise": {
        "name": "Threshold Intervals",
        "intent": "hard",
        "phases": "build,specificity",
        "erg_only": False,
    },
    "over_unders": {
        "name": "Threshold Over-Unders",
        "intent": "hard",
        "phases": "build,specificity",
        "erg_only": False,
    },
    "vo2_long": {"name": "Classic VO2 Max", "intent": "hard", "phases": "build,specificity", "erg_only": False},
    "vo2_4x8": {"name": "Seiler 4x8 min Intervals", "intent": "hard", "phases": "build,specificity", "erg_only": False},
    "vo2_short_30_15": {"name": "Ronnestad 30/15s", "intent": "hard", "phases": "build,specificity", "erg_only": True},
    "race_surges": {"name": "Threshold + Surges", "intent": "hard", "phases": "specificity", "erg_only": False},
    "climb_pacing": {"name": "Sustained Climb Pacing", "intent": "steady", "phases": "specificity", "erg_only": False},
    "taper_openers": {"name": "Taper Sharpener", "intent": "steady", "phases": "taper", "erg_only": False},
    "field_test": {"name": "FTP / CP Field Test", "intent": "test_20min", "phases": "retest", "erg_only": False},
}

_LADDERS = {
    "tempo_blocks": ((2, 15), (2, 20), (3, 20), (2, 30)),
    "sweet_spot": ((3, 10), (3, 12), (3, 15), (2, 20)),
    "threshold_cruise": ((3, 8), (3, 10), (4, 10), (2, 20)),
    "vo2_long": ((4, 4), (5, 4), (4, 5), (5, 5)),
    "vo2_4x8": ((3, 6), (3, 8), (4, 6), (4, 8)),
    "climb_pacing": ((2, 15), (2, 20), (3, 15), (2, 25)),
}


def archetype_menu(erg_on: bool = False) -> list[dict]:
    """Compact archetype catalog sent in plan.archetypes (ERG-only entries omitted when erg_on is False)."""
    return [
        {"key": k, "name": meta["name"], "intent": meta["intent"], "phases": meta["phases"]}
        for k, meta in ARCHETYPES.items()
        if erg_on or not meta["erg_only"]
    ]


def _build_items(key: str, level: int, minutes: int | None, erg_on: bool) -> tuple[list[dict], str, str]:
    idx = level - 1
    meta = ARCHETYPES[key]
    intent, default_name = meta["intent"], meta["name"]

    if key == "recovery_spin":
        mins = minutes or (30, 40, 45, 60)[idx]
        return _steady(mins, 45, 55, intent, erg_on), intent, f"Easy Recovery Spin ({mins} min)"

    if key == "endurance":
        mins = minutes or (45, 60, 90, 120)[idx]
        return _steady(mins, 58, 72, intent, erg_on), intent, f"Steady Endurance ({mins} min)"

    if key == "endurance_long":
        mins = minutes or (90, 120, 150, 180)[idx]
        return _steady(mins, 60, 72, intent, erg_on), intent, f"Long Aerobic Ride ({mins} min)"

    if key == "durability_late_tempo":
        reps, wm = ((1, 20), (2, 15), (1, 30), (2, 20))[idx]
        late_s = reps * wm * 60 + (0 if reps == 1 else reps * 300)
        total_m = max(minutes or (90, 105, 120, 150)[idx], round((late_s + 2700) / 60))
        z2_s = max(1800, total_m * 60 - late_s - 900)
        late = (
            [_step("active", wm * 60, 78, 86)]
            if reps == 1
            else [_rep(reps, _step("active", wm * 60, 78, 86), _step("recover", 300, 55, 65))]
        )
        items = [_step("warmup", 600, 50, 62), _step("active", z2_s, 60, 70), *late, _step("cooldown", 300, 48, 58)]
        return items, intent, f"Endurance + Late Tempo ({reps}x{wm} min)"

    if key in ("tempo_blocks", "sweet_spot", "threshold_cruise", "climb_pacing"):
        reps, wm = _LADDERS[key][idx]
        low, high = {
            "tempo_blocks": (76, 87),
            "sweet_spot": (88, 94),
            "threshold_cruise": (95, 100),
            "climb_pacing": (85, 95),
        }[key]
        return _blocks(reps, wm, 5, low, high, minutes, erg_on), intent, f"{default_name} ({reps}x{wm} min)"

    if key in ("vo2_long", "vo2_4x8"):
        reps, wm = _LADDERS[key][idx]
        low, high = (106, 115) if key == "vo2_long" else (102, 108)
        return _blocks(reps, wm, 4, low, high, minutes, erg_on), intent, f"{default_name} ({reps}x{wm} min)"

    if key == "over_unders":
        reps = (3, 3, 4, 3)[idx]
        if erg_on:
            sub = (3, 4, 3, 5)[idx]  # each sub = 2m under + 1m over = 3m -> 9/12/9/15m
            block = [
                _rep(sub, _step("active", 120, 92, 95), _step("active", 60, 103, 106)),
                _step("recover", 300, 50, 60),
            ]
            main = [item for _ in range(reps) for item in block]
            return (
                _wrap(main, reps * (sub * 180 + 300), minutes, erg_on),
                intent,
                f"Threshold Over-Unders ({reps}x{sub * 3} min)",
            )
        # Non-ERG: 3-minute steps (>= 180 s) alternating under (92-95%) and over (103-106%)
        pairs = (1, 2, 2, 2)[idx]
        reps_ne = (3, 2, 3, 4)[idx]
        block = [
            *([_step("active", 180, 92, 95), _step("active", 180, 103, 106)] * pairs),
            _step("recover", 300, 50, 60),
        ]
        main = [item for _ in range(reps_ne) for item in block]
        return (
            _wrap(main, reps_ne * (pairs * 360 + 300), minutes, erg_on),
            intent,
            f"Threshold Over-Unders ({reps_ne}x{pairs * 6} min)",
        )

    if key == "vo2_short_30_15":
        sets, reps = ((2, 10), (3, 10), (3, 12), (3, 13))[idx]
        main: list[dict] = []
        for s in range(sets):
            main.append(_rep(reps, _step("active", 30, 115, 125), _step("recover", 15, 50, 60)))
            if s < sets - 1:
                main.append(_step("recover", 180, 50, 60))
        main_s = sets * reps * 45 + (sets - 1) * 180
        return _wrap(main, main_s, minutes, erg_on), intent, f"Ronnestad 30/15s ({sets}x{reps})"

    if key == "race_surges":
        reps = (3, 4, 5, 6)[idx]
        if erg_on:
            main = [
                _rep(reps, _step("active", 180, 92, 98), _step("active", 30, 120, 130), _step("recover", 180, 50, 60))
            ]
            return _wrap(main, reps * 390, minutes, erg_on), intent, f"Threshold + Surges ({reps}x3.5 min)"
        main = [_rep(reps, _step("active", 180, 92, 98), _step("active", 180, 108, 115), _step("recover", 240, 50, 60))]
        return _wrap(main, reps * 600, minutes, erg_on), intent, f"Threshold + Surges ({reps}x6 min)"

    if key == "taper_openers":
        reps = (2, 3, 4, 4)[idx]
        default_m = (45, 50, 55, 60)[idx]
        return _blocks(reps, 3, 4, 100, 105, minutes or default_m, erg_on), intent, f"Taper Sharpener ({reps}x3 min)"

    # field_test: L1 = 20-min FTP, L2 = 2x8-min FTP, L3/L4 = 3/7/12-min CP
    if level == 2:
        items = _blocks(2, 8, 10, 100, 110, minutes or 55, erg_on)
        return items, "test_8min", "2x8-minute FTP Test"
    if level >= 3:
        main = [
            _step("active", 180, 115, 135),
            _step("recover", 1800, 50, 60),
            _step("active", 420, 105, 118),
            _step("recover", 1800, 50, 60),
            _step("active", 720, 100, 110),
        ]
        return _wrap(main, 180 + 1800 + 420 + 1800 + 720, minutes, erg_on), "test_cp", "3/7/12-minute CP Test"
    items = _wrap([_step("active", 1200, 98, 108)], 1200, minutes or 50, erg_on)
    return items, "test_20min", "20-minute FTP Test"


def build_archetype(
    key: str,
    level: int = 1,
    *,
    minutes: int | None = None,
    erg_on: bool = False,
    name: str | None = None,
    notes: str | None = None,
) -> dict:
    """Compile one curated archetype + level into a validated <workout> dict."""
    if key not in ARCHETYPES:
        raise ValueError(f"Unknown workout archetype {key!r}.")
    if ARCHETYPES[key]["erg_only"] and not erg_on:
        raise ValueError(f"{key} requires ERG mode (steps under 3 minutes are not allowed without ERG).")
    if isinstance(level, bool) or not isinstance(level, int) or not (1 <= level <= 4):
        raise ValueError("Archetype level must be an integer between 1 and 4.")
    if minutes is not None and (
        isinstance(minutes, bool) or not isinstance(minutes, int) or not (15 <= minutes <= 360)
    ):
        raise ValueError("Archetype minutes must be an integer between 15 and 360.")
    if name is not None and not isinstance(name, str):
        raise ValueError("Archetype name must be text.")
    if notes is not None and not isinstance(notes, str):
        raise ValueError("Archetype notes must be text.")
    items, intent, default_name = _build_items(key, level, minutes, erg_on)
    clean_name = (name.strip() if name and name.strip() else default_name)[:80]
    workout: dict = {"name": clean_name, "intent": intent, "items": items}
    if notes and notes.strip():
        workout["notes"] = notes.strip()[:512]
    problems = check_workout(workout, erg_on=erg_on)
    if problems:
        raise ValueError("; ".join(p.message for p in problems))
    return workout
