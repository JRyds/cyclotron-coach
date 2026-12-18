"""Read-only view model for coach plan cards (M3 slice 4): week basis lines, preview lists, step charts."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.calendar import api as calendar
from cyclotron.web import _workout_chart as wchart


def _day_text(d: date) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def _intent_name(intent: str | None) -> str:
    if not intent:
        return ""
    return activities.LABEL_NAMES.get(intent, intent.replace("_", " ").capitalize())


def _week_lines(weeks: list[dict]) -> list[str]:
    lines: list[str] = []
    for w in weeks:
        try:
            start = date.fromisoformat(w["start"])
            start_text = f"{start.day} {start:%B}"
        except (KeyError, ValueError, TypeError):
            start_text = str(w.get("start") or "")
        reason = str(w.get("reason") or "").strip().rstrip(".")
        lines.append(f"Week of {start_text}: {reason}.")
    return lines


def _fallback_lists(
    athlete_id: int, plan_data: dict, figures: dict, today: date
) -> tuple[list[dict], list[dict], list[dict]]:
    """Build display lists from stored proposal JSON when a closed card can no longer be previewed live."""
    added, moved, removed = [], [], []
    workouts_raw = plan_data.get("workouts") or {}
    own_reasons = {o["session_id"]: o["reason"] for o in (plan_data.get("own_sessions") or []) if "session_id" in o}
    for c in plan_data.get("changes") or []:
        kind = c.get("kind")
        if kind == "add":
            w_obj = None
            if c.get("workout") and c["workout"] in workouts_raw:
                try:
                    w_obj = calendar.Workout.model_validate(workouts_raw[c["workout"]])
                except ValueError:
                    w_obj = None
            elif c.get("library_id"):
                stored = calendar.workout(athlete_id, c["library_id"])
                w_obj = stored.workout if stored else None
            if w_obj is None:
                continue
            day = date.fromisoformat(c["date"])
            added.append(
                {
                    "day": _day_text(day),
                    "name": w_obj.name,
                    "intent": _intent_name(w_obj.intent),
                    "duration": calendar.duration_text(w_obj),
                    "bars": wchart.chart_view(w_obj, figures),
                    "steps": wchart.plan_steps(w_obj, figures),
                }
            )
        elif kind == "move":
            sid = c.get("session_id")
            day = date.fromisoformat(c["date"])
            reason = own_reasons.get(sid)
            live = calendar.session(athlete_id, sid, today) if isinstance(sid, int) else None
            moved.append(
                {
                    "day": f"{_day_text(date.fromisoformat(live.local_date))} → {_day_text(day)}"
                    if live
                    else f"→ {_day_text(day)}",
                    "name": live.name if live else "Moved session",
                    "intent": _intent_name(live.intent) if live else "",
                    "duration": live.duration if live else "",
                    "own_session": reason is not None,
                    "reason": reason,
                }
            )
        elif kind == "remove":
            sid = c.get("session_id")
            reason = own_reasons.get(sid)
            live = calendar.session(athlete_id, sid, today) if isinstance(sid, int) else None
            removed.append(
                {
                    "day": _day_text(date.fromisoformat(live.local_date)) if live else "",
                    "name": live.name if live else "Removed session",
                    "intent": _intent_name(live.intent) if live else "",
                    "duration": live.duration if live else "",
                    "own_session": reason is not None,
                    "reason": reason,
                }
            )
    return added, moved, removed


def build_view(athlete_id: int, action: dict, today: date) -> dict:
    """Build the template context for one plan action card (read-only, never writes)."""
    proposal = action.get("proposal") or {}
    content = proposal.get("content") or {}
    plan_data = content.get("plan") or {}
    weeks = _week_lines(content.get("weeks") or [])
    figures = wchart.figures_for(athlete_id, today)
    status = action.get("status", "open")

    prev = calendar.preview(athlete_id, plan_data, today) if plan_data else calendar.Preview(problems=["Missing plan."])
    base_change_id = proposal.get("base_change_id")
    is_stale = (
        status == "open" and base_change_id is not None and calendar.latest_change_id(athlete_id) > base_change_id
    )

    if prev.problems:
        added, moved, removed = _fallback_lists(athlete_id, plan_data, figures, today)
    else:
        added = [
            {
                "day": _day_text(item.date),
                "name": item.name,
                "intent": _intent_name(item.intent),
                "duration": item.duration,
                "bars": wchart.chart_view(item.workout, figures),
                "steps": wchart.plan_steps(item.workout, figures),
            }
            for item in prev.added
        ]
        moved = [
            {
                "day": f"{_day_text(item.from_date)} → {_day_text(item.to_date)}",
                "name": item.name,
                "intent": _intent_name(item.intent),
                "duration": item.duration,
                "own_session": item.own_session,
                "reason": item.reason,
            }
            for item in prev.moved
        ]
        removed = [
            {
                "day": _day_text(item.date),
                "name": item.name,
                "intent": _intent_name(item.intent),
                "duration": item.duration,
                "own_session": item.own_session,
                "reason": item.reason,
            }
            for item in prev.removed
        ]

    notice = None
    show_accept = False
    show_decline = False
    if status == "open":
        if is_stale:
            notice = "Your calendar changed since the coach wrote this. Ask the coach again."
            show_decline = True
        elif prev.problems:
            notice = f"This plan can no longer be applied: {' '.join(prev.problems)} Ask the coach again."
            show_decline = True
        else:
            show_accept = True
            show_decline = True
    elif status == "superseded":
        notice = "Superseded: replaced by a newer plan or your calendar changed since the coach wrote this."

    return {
        "weeks": weeks,
        "added": added,
        "moved": moved,
        "removed": removed,
        "notice": notice,
        "show_accept": show_accept,
        "show_decline": show_decline,
        "figures": figures,
    }


_PHASE_LABELS = {
    "base": "Base",
    "build": "Build",
    "specificity": "Specificity",
    "taper": "Taper",
    "deload": "Deload",
    "maintenance": "Maintenance",
    "retest": "Retest",
}


def _short_date(d: date) -> str:
    return f"{d.day} {d:%b}"


def roadmap_view(action: dict) -> dict | None:
    """Compact block breakdown for a roadmap action card (shown before and after Accept)."""
    content = (action.get("proposal") or {}).get("content") or {}
    weeks = content.get("weeks") or []
    if not isinstance(weeks, list) or not weeks:
        return None
    blocks: list[dict] = []
    for w in weeks:
        if not isinstance(w, dict):
            continue
        label = str(w.get("block_label") or _PHASE_LABELS.get(w.get("phase"), "") or "Block").strip()
        phase = _PHASE_LABELS.get(w.get("phase"), str(w.get("phase") or "").capitalize())
        focus = str(w.get("focus") or "").strip().rstrip(".")
        try:
            ws = date.fromisoformat(w["week_start"])
        except (KeyError, ValueError, TypeError):
            ws = None
        if blocks and blocks[-1]["label"] == label and blocks[-1]["phase"] == phase:
            blocks[-1]["count"] += 1
            if ws is not None:
                blocks[-1]["end"] = ws + timedelta(days=6)
        else:
            blocks.append(
                {
                    "label": label,
                    "phase": phase,
                    "count": 1,
                    "start": ws,
                    "end": ws + timedelta(days=6) if ws is not None else None,
                    "focus": focus,
                }
            )
    formatted = [
        {
            "label": b["label"],
            "phase": b["phase"],
            "weeks": "1 week" if b["count"] == 1 else f"{b['count']} weeks",
            "range": f"{_short_date(b['start'])} – {_short_date(b['end'])}" if b["start"] and b["end"] else "",
            "focus": b["focus"],
        }
        for b in blocks
    ]
    goal_date = None
    if content.get("goal_date"):
        try:
            gd = date.fromisoformat(str(content["goal_date"]))
            goal_date = f"{gd.day} {gd:%b} {gd.year}"
        except ValueError:
            goal_date = str(content["goal_date"])
    parts = [
        p
        for p in (
            str(content.get("goal_label") or "").strip(),
            f"by {goal_date}" if goal_date else "",
            f"{len(weeks)} week{'s' if len(weeks) != 1 else ''}",
        )
        if p
    ]
    return {
        "header": " · ".join(parts),
        "goal_label": str(content.get("goal_label") or "").strip(),
        "goal_date": goal_date,
        "total_weeks": len(weeks),
        "blocks": formatted,
    }


def enrich_card(athlete_id: int, action: dict, today: date) -> dict:
    """Return a copy of a plan or roadmap action card with its read-only view attached."""
    kind = action.get("kind")
    if kind == "plan":
        return {**action, "plan_view": build_view(athlete_id, action, today)}
    if kind == "roadmap":
        rv = roadmap_view(action)
        return {**action, "roadmap_view": rv} if rv else action
    return action


def enrich_thread(athlete_id: int, thread: dict | None, today: date) -> dict | None:
    """Attach plan_view and roadmap_view to action cards inside a thread's messages."""
    if not thread:
        return thread
    for msg in thread.get("messages") or []:
        if msg.get("actions"):
            msg["actions"] = [enrich_card(athlete_id, a, today) for a in msg["actions"]]
    return thread
