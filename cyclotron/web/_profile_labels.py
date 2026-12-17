"""Labels, step metadata, and Step 8 review formatting for v2 Onboarding and Settings > What the coach knows."""

from cyclotron.athletes import api as athletes

DAYS = athletes.DAYS
DAY_MINUTES = athletes.DAY_MINUTES
SESSION_MINUTES = athletes.SESSION_MINUTES
LEG_ACTIVITIES = athletes.LEG_ACTIVITIES

DAY_MIN_LABELS = {
    30: "30 min",
    45: "45 min",
    60: "1 h",
    90: "1 h 30",
    120: "2 h",
    180: "3 h",
    240: "4 h or more",
}
TRAINER_LABELS = (
    ("smart_trainer", "Smart trainer"),
    ("rollers", "Rollers"),
    ("basic_trainer", "Basic trainer"),
    ("no_indoor", "No indoor riding"),
    ("other", "Other"),
)
ACTIVITY_LABELS = (
    ("strength", "Strength or bodyweight"),
    ("walking", "Walking"),
    ("hiking", "Hiking"),
    ("running", "Running"),
    ("swimming", "Swimming"),
    ("yoga", "Yoga or mobility"),
    ("other", "Other"),
)
LEG_LABELS = (("yes", "Yes"), ("a_little", "A little"), ("no", "No"))
AWAY_LABELS = (
    ("holiday", "Holiday or travel"),
    ("busy", "Busy with work or family"),
    ("other", "Other"),
)
EVENT_LABELS = (
    ("gran_fondo", "Gran fondo"),
    ("race", "Race"),
    ("brevet", "Brevet"),
    ("multi_day", "Multi-day"),
)
MEASURE_LABELS = (
    ("ftp", "FTP"),
    ("best_5min", "Best 5-minute power"),
    ("best_20min", "Best 20-minute power"),
    ("watts_at_z2", "Watts at the middle of Power Z2"),
)
INJURY_LABELS = (
    ("knee", "Knee"),
    ("hip", "Hip"),
    ("lower_back", "Lower back"),
    ("neck_shoulder", "Neck or shoulder"),
    ("hand_wrist", "Hand or wrist"),
    ("foot_ankle", "Foot or ankle"),
    ("other", "Other"),
)
MIX_LABELS = (
    ("pyramidal", "Pyramidal"),
    ("polarised", "Polarised"),
    ("threshold", "Threshold"),
    ("not_sure", "Not sure"),
)
INPUT_LEVEL_LABELS = (
    ("reviews", "Reviews only"),
    ("questions", "Questions"),
    ("suggestions", "Suggestions"),
)
DETAIL_LABELS = (("brief", "Brief"), ("standard", "Standard"), ("full", "Full"))
ENCOURAGEMENT_LABELS = (("measured", "Measured"), ("moderate", "Moderate"), ("plenty", "Plenty"))

STEP_META = {
    2: ("Your week", "Days you can usually ride, time available each day, and your indoor trainer setup."),
    3: (
        "Other regular sessions",
        "Non-cycling activities you do each week so the coach plans rides around leg fatigue.",
    ),
    4: ("Days away", "Dates when you can't ride (holiday, travel, or busy) so the coach leaves those days blank."),
    5: ("Goals", "Up to 3 dated goals with one Main goal the coach plans towards, or Maintenance mode."),
    6: ("Current injuries", "Current injuries or pain that affect riding now. Remove an entry once it heals."),
    7: (
        "How the coach works with you",
        "How the coach writes ride notes, how proactive it is, and your intensity mix.",
    ),
}

CHOICES_CTX = {
    "days": DAYS,
    "day_minutes": [(m, DAY_MIN_LABELS[m]) for m in DAY_MINUTES],
    "session_minutes": [(m, f"{m} min") for m in SESSION_MINUTES],
    "trainers": TRAINER_LABELS,
    "activities": ACTIVITY_LABELS,
    "leg_activities": LEG_ACTIVITIES,
    "leg_fatigue": LEG_LABELS,
    "away_kinds": AWAY_LABELS,
    "event_types": EVENT_LABELS,
    "measures": MEASURE_LABELS,
    "injury_areas": INJURY_LABELS,
    "intensity_mixes": MIX_LABELS,
    "input_levels": INPUT_LEVEL_LABELS,
    "details": DETAIL_LABELS,
    "encouragements": ENCOURAGEMENT_LABELS,
}


def _lbl(pairs: tuple[tuple[str, str], ...], key: str | None) -> str:
    return dict(pairs).get(key or "", key or "Not set")


def summary_sections(draft: dict) -> list[dict]:
    """Read-only summary groups for Step 8 (Check and save), one per step 2–7."""
    wk = draft.get("week") or {}
    days_map = wk.get("days") or {}
    day_items = [f"{d[:3]} ({DAY_MIN_LABELS.get(m, 'not set')})" for d in DAYS if d in days_map for m in (days_map[d],)]
    trainer_txt = wk.get("trainer_other") if wk.get("trainer") == "other" else _lbl(TRAINER_LABELS, wk.get("trainer"))
    week_rows = [("Riding days", ", ".join(day_items) or "Not set"), ("Indoor trainer", trainer_txt or "Not set")]
    if wk.get("trainer") == "smart_trainer":
        erg_txt = {True: "Yes", False: "No"}.get(wk.get("erg"), "Not set")
        week_rows.append(("ERG mode", erg_txt))

    other = (draft.get("other_sessions") or {}).get("sessions") or []
    other_rows = []
    for s in other:
        name = s["name"] if s["activity"] == "other" else _lbl(ACTIVITY_LABELS, s["activity"])
        parts = [f"{s['times']}x/wk", f"{s['minutes']} min"]
        if s.get("days"):
            parts.append(", ".join(d[:3] for d in s["days"]))
        if s.get("legs"):
            parts.append(f"tires legs: {_lbl(LEG_LABELS, s['legs']).lower()}")
        other_rows.append((name, " · ".join(parts)))
    if not other_rows:
        other_rows = [("Other sessions", "None")]

    away = (draft.get("away") or {}).get("ranges") or []
    away_rows = [(f"{r['from_date']} to {r['to_date']}", _lbl(AWAY_LABELS, r.get("kind"))) for r in away] or [
        ("Days away", "None")
    ]

    gsec = draft.get("goals_v2") or {}
    goal_rows = []
    if gsec.get("maintenance"):
        goal_rows.append(("Mode", "Maintenance (hold current fitness, no peak or taper)"))
    else:
        for g in gsec.get("goals") or []:
            tag = "Main goal" if g.get("main") else "Goal"
            if g["kind"] == "metric":
                desc = f"{_lbl(MEASURE_LABELS, g.get('measure'))}: {g.get('target_value')} W by {g.get('by')}"
            else:
                extras = [_lbl(EVENT_LABELS, g.get("event_type"))]
                if g.get("days"):
                    extras.append(f"{g['days']} days")
                if g.get("distance_km"):
                    extras.append(f"{g['distance_km']} km")
                if g.get("climbing_m") is not None:
                    extras.append(f"{g['climbing_m']} m climbing")
                desc = f"{g.get('event_name')} ({', '.join(extras)}) on {g.get('by')}"
            goal_rows.append((tag, desc))
    if not goal_rows:
        goal_rows = [("Goals", "Not set")]

    isec = draft.get("injuries_v2") or {}
    inj_rows = []
    if not isec.get("has_injury"):
        inj_rows.append(("Current injuries", "None"))
    else:
        for i in isec.get("injuries") or []:
            area = i["area_other"] if i["area"] == "other" else _lbl(INJURY_LABELS, i["area"])
            inj_rows.append((area, i.get("note") or "No extra note"))

    pref = draft.get("preferences") or {}
    cs = draft.get("coach_settings") or {}
    pref_rows = [
        ("What the coach does", _lbl(INPUT_LEVEL_LABELS, cs.get("input_level"))),
        ("Detail", _lbl(DETAIL_LABELS, cs.get("detail"))),
        ("Encouragement", _lbl(ENCOURAGEMENT_LABELS, cs.get("encouragement"))),
        ("Intensity mix", _lbl(MIX_LABELS, pref.get("intensity_mix"))),
        ("Notes", pref.get("notes") or "None"),
    ]
    return [
        {"step": 2, "title": STEP_META[2][0], "rows": week_rows},
        {"step": 3, "title": STEP_META[3][0], "rows": other_rows},
        {"step": 4, "title": STEP_META[4][0], "rows": away_rows},
        {"step": 5, "title": STEP_META[5][0], "rows": goal_rows},
        {"step": 6, "title": STEP_META[6][0], "rows": inj_rows},
        {"step": 7, "title": STEP_META[7][0], "rows": pref_rows},
    ]
