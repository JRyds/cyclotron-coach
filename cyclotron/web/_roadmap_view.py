"""Read-only month-by-week grid view model for Training Block Roadmaps (Coach cards & Progress)."""

import re
from datetime import date, timedelta

from cyclotron.calendar import api as calendar

_PHASE_META = {
    "deload": ("Rest", "deload"),
    "base": ("Base", "base"),
    "build": ("Build", "build"),
    "specificity": ("Specificity", "specificity"),
    "taper": ("Taper", "taper"),
    "maintenance": ("Maintain", "maintenance"),
    "retest": ("Check", "retest"),
}
_PHASE_ORDER = ("deload", "base", "build", "specificity", "taper", "maintenance", "retest")
_DIR_META = {
    "build": ("↗", "load up"),
    "hold": ("→", "hold"),
    "deload": ("↘", "ease"),
    "taper": ("↘", "taper"),
}


def _session_label(ref: str) -> str:
    """Turn 'sweet_spot:L2' into 'Sweet Spot L2' using the curated archetype title when known."""
    key, _, lvl = ref.partition(":")
    arch = calendar.ARCHETYPES.get(key)
    name = arch["name"] if arch else key.replace("_", " ").title()
    return f"{name} {lvl}" if lvl else name


def _header(goal_label: str, raw_goal_date: str | None, total_weeks: int) -> str:
    parts: list[str] = []
    if goal_label:
        parts.append(goal_label)
    if raw_goal_date:
        try:
            gd = date.fromisoformat(str(raw_goal_date))
            date_text = f"{gd.day} {gd:%b} {gd.year}"
            lower_lbl = goal_label.lower()
            already_named = bool(
                re.search(rf"\b{gd.day}\b", lower_lbl)
                and re.search(rf"\b(?:{gd:%b}|{gd:%B})\b", lower_lbl, re.IGNORECASE)
            )
            if not already_named:
                parts.append(f"by {date_text}")
        except ValueError:
            parts.append(f"by {raw_goal_date}")
    parts.append(f"{total_weeks} week{'s' if total_weeks != 1 else ''}")
    return " · ".join(parts)


def build_grid(content: dict | None, today: date | None = None) -> dict | None:
    """Build a month-by-week roadmap grid dict from a roadmap content/record dict."""
    if not isinstance(content, dict):
        return None
    raw_weeks = content.get("weeks") or []
    if not isinstance(raw_weeks, list) or not raw_weeks:
        return None

    months: list[dict] = []
    seen_phases: set[str] = set()
    for w in raw_weeks:
        if not isinstance(w, dict):
            continue
        try:
            ws = date.fromisoformat(str(w["week_start"]))
        except (KeyError, ValueError, TypeError):
            continue
        phase_key = str(w.get("phase") or "base")
        phase_label, phase_cls = _PHASE_META.get(phase_key, (phase_key.capitalize(), "base"))
        seen_phases.add(phase_cls)
        arrow, dir_label = _DIR_META.get(str(w.get("load_direction") or "hold"), ("→", "hold"))
        block_label = str(w.get("block_label") or phase_label).strip()
        w_in = w.get("week_in_block")
        b_wks = w.get("block_weeks")
        block = f"{block_label} · Wk {w_in}/{b_wks}" if w_in and b_wks else block_label
        focus = str(w.get("focus") or "").strip().rstrip(".")
        sessions = [_session_label(str(ref)) for ref in (w.get("key_archetypes") or []) if ref]
        is_current = bool(today is not None and ws <= today <= ws + timedelta(days=6))

        ym = (ws.year, ws.month)
        if not months or months[-1]["ym"] != ym:
            months.append({"ym": ym, "label": f"{ws:%b}", "weeks": []})
        months[-1]["weeks"].append(
            {
                "date": f"{ws.day} {ws:%b}",
                "phase": phase_cls,
                "phase_label": phase_label,
                "dir": arrow,
                "dir_label": dir_label,
                "block": block,
                "focus": focus,
                "sessions": sessions,
                "is_current": is_current,
            }
        )

    if not months:
        return None
    cols = max(5, max(len(m["weeks"]) for m in months))
    for m in months:
        m["pad"] = max(0, cols - len(m["weeks"]))

    total_weeks = sum(len(m["weeks"]) for m in months)
    legend = [{"phase": p, "label": _PHASE_META[p][0]} for p in _PHASE_ORDER if p in seen_phases]
    goal_label = str(content.get("goal_label") or "").strip()
    return {
        "header": _header(goal_label, content.get("goal_date"), total_weeks),
        "months": months,
        "legend": legend,
        "total_weeks": total_weeks,
    }
