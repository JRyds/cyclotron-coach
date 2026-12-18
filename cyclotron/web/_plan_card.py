"""Read-only view model for coach plan cards (M3 slice 4): week basis lines, preview lists, step charts."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.calendar import api as calendar
from cyclotron.web import _roadmap_view, _workout_chart as wchart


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


def enrich_card(athlete_id: int, action: dict, today: date) -> dict:
    """Return a copy of a plan or roadmap action card with its read-only view attached."""
    kind = action.get("kind")
    if kind == "plan":
        return {**action, "plan_view": build_view(athlete_id, action, today)}
    if kind == "roadmap":
        content = (action.get("proposal") or {}).get("content")
        rv = _roadmap_view.build_grid(content, today)
        return {**action, "roadmap_view": rv} if rv else action
    return action


def enrich_thread(athlete_id: int, thread: dict | None, today: date) -> dict | None:
    """Attach plan_view and roadmap_view to action cards, and open planning questions for reply buttons."""
    if not thread:
        return thread
    msgs = thread.get("messages") or []
    for msg in msgs:
        if msg.get("actions"):
            msg["actions"] = [enrich_card(athlete_id, a, today) for a in msg["actions"]]
    open_questions: list[dict] = []
    if msgs and not thread.get("before_profile_start"):
        last = msgs[-1]
        body = last.get("body") or {}
        qs = body.get("questions") or []
        if last.get("role") == "coach" and qs:
            q_choices = body.get("question_choices") or []
            open_questions = [
                {
                    "index": idx,
                    "prompt": q,
                    "choices": list(q_choices[idx - 1])
                    if idx - 1 < len(q_choices) and isinstance(q_choices[idx - 1], list)
                    else [],
                }
                for idx, q in enumerate(qs, 1)
            ]
            last["hide_inline_questions"] = True
    thread["open_plan_questions"] = open_questions
    return thread
