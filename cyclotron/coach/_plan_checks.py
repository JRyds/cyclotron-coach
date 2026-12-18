"""Checks that refuse a bad coach plan before any card is stored, plus store_plan_card (M3 slice 3)."""

from datetime import date, timedelta

from pydantic import ValidationError

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _plan, _store
from cyclotron.coach._plan import AddChange, CoachPlan, MoveChange, RemoveChange, RideBasis
from cyclotron.platform import api as platform

MAX_WEEKS = 2
MAX_HARD_SESSIONS_PER_WEEK = 2
HARD_POWER_HIGH_PCT = 105
_ITEM_TAG_HINT = (
    'every workout item needs "item": "step" or "item": "repeat". '
    "A step also needs type, duration_kind, a duration and a target; a repeat needs count and steps."
)


def _is_workout_item_tag_error(err: dict) -> bool:
    loc = err.get("loc", ())
    return (
        err.get("type") in ("union_tag_not_found", "union_tag_invalid")
        and len(loc) == 4
        and loc[0] == "workouts"
        and loc[2] == "items"
        and isinstance(loc[3], int)
    )


def _validation_messages(exc: ValidationError) -> list[str]:
    out: list[str] = []
    for err in exc.errors(include_url=False, include_input=False):
        loc = ".".join(str(part) for part in err.get("loc", ()))
        msg = _ITEM_TAG_HINT if _is_workout_item_tag_error(err) else err["msg"].removeprefix("Value error, ")
        out.append(f"{loc}: {msg}" if loc else msg)
    return out


def _in_listed_weeks(day: date, plan: CoachPlan) -> bool:
    return any(w.start <= day <= w.start + timedelta(days=6) for w in plan.weeks)


def _package_ride_ids(package: dict) -> set[int]:
    plan_section = package.get("plan") if isinstance(package, dict) else None
    rides = (plan_section or {}).get("rides") or []
    return {r["id"] for r in rides if isinstance(r, dict) and isinstance(r.get("id"), int)}


def _workout_is_hard(workout: calendar.Workout | None) -> bool:
    """True when a workout has intent 'hard' or any step with a power target high_pct > 105."""
    if workout is None:
        return False
    if workout.intent == "hard":
        return True
    for step, _, _ in calendar.flat_steps(workout):
        for target in step.targets:
            if target.is_power and target.high_pct is not None and target.high_pct > HARD_POWER_HIGH_PCT:
                return True
    return False


def _week_minutes_and_hard(
    athlete_id: int,
    coach_plan: CoachPlan,
    package: dict,
    today: date,
) -> list[str]:
    """Check weekly riding minutes against max_week_ride_minutes and hard sessions against 2/week."""
    plan_section = (package.get("plan") or {}) if isinstance(package, dict) else {}
    cap = plan_section.get("max_week_ride_minutes")
    ride_minutes_by_week = plan_section.get("ride_minutes_by_week") or {}
    above_by_week = plan_section.get("above_threshold_rides_by_week") or {}

    win_start, win_end = calendar.window(today)
    existing = calendar.sessions(athlete_id, win_start, win_end, today)
    removed_ids = {c.session_id for c in coach_plan.changes if isinstance(c, RemoveChange)}
    moved_dates = {c.session_id: c.date for c in coach_plan.changes if isinstance(c, MoveChange)}

    planned_min_by_wk: dict[str, int] = {}
    planned_hard_by_wk: dict[str, int] = {}

    for s in existing:
        if s.missed or s.activity_id is not None or s.id in removed_ids:
            continue
        eff_date = moved_dates.get(s.id, date.fromisoformat(s.local_date))
        if eff_date < today:
            continue
        wk_iso = (eff_date - timedelta(days=eff_date.weekday())).isoformat()
        planned_min_by_wk[wk_iso] = planned_min_by_wk.get(wk_iso, 0) + round(s.planned_s / 60)
        is_hard = s.intent == "hard"
        if not is_hard and s.workout_id:
            stored = calendar.workout(athlete_id, s.workout_id)
            is_hard = _workout_is_hard(stored.workout if stored else None)
        if is_hard:
            planned_hard_by_wk[wk_iso] = planned_hard_by_wk.get(wk_iso, 0) + 1

    for c in coach_plan.changes:
        if not isinstance(c, AddChange) or c.date < today:
            continue
        if c.workout is not None:
            w = coach_plan.workouts.get(c.workout)
        elif c.library_id is not None:
            stored = calendar.workout(athlete_id, c.library_id)
            w = stored.workout if stored else None
        else:
            w = None
        if w is None:
            continue
        wk_iso = (c.date - timedelta(days=c.date.weekday())).isoformat()
        planned_min_by_wk[wk_iso] = planned_min_by_wk.get(wk_iso, 0) + round(calendar.planned_seconds(w) / 60)
        if _workout_is_hard(w):
            planned_hard_by_wk[wk_iso] = planned_hard_by_wk.get(wk_iso, 0) + 1

    out: list[str] = []
    for week in coach_plan.weeks:
        wk_iso = week.start.isoformat()
        label = f"Week starting {wk_iso}"
        if wk_iso in ride_minutes_by_week:
            ridden_min = ride_minutes_by_week[wk_iso] or 0
        elif week.start <= today:
            wk_end = min(week.start + timedelta(days=6), today)
            rides = [
                a
                for a in activities.list(athlete_id, start=wk_iso, end=wk_end.isoformat())
                if a.get("sport") == "cycling"
            ]
            ridden_min = round(sum(a.get("timer_s") or 0 for a in rides) / 60)
        else:
            ridden_min = 0
        total_min = ridden_min + planned_min_by_wk.get(wk_iso, 0)
        if cap is not None and total_min > cap:
            out.append(f"{label} plans {total_min} riding minutes, above the cap of {cap} minutes.")

        done_hard = above_by_week.get(wk_iso) or 0
        total_hard = done_hard + planned_hard_by_wk.get(wk_iso, 0)
        if total_hard > MAX_HARD_SESSIONS_PER_WEEK:
            out.append(
                f"{label} has {total_hard} hard sessions; plan at most {MAX_HARD_SESSIONS_PER_WEEK} sessions "
                "a week with Above threshold work."
            )
    return out


_ARCHETYPE_KEYS = frozenset(("archetype", "level", "minutes", "name", "notes"))


def _expand_archetypes(athlete_id: int, raw_content: dict, today: date) -> tuple[dict, list[str]]:
    """Compile any {archetype, level, minutes} workout specs into standard <workout> dicts."""
    if not isinstance(raw_content, dict) or not isinstance(raw_content.get("workouts"), dict):
        return raw_content, []
    workouts = raw_content["workouts"]
    if not any(isinstance(spec, dict) and "archetype" in spec for spec in workouts.values()):
        return raw_content, []
    erg_on = bool(athletes.settings_on(athlete_id, today).get("erg"))
    out_workouts, errs = {}, []
    for k, spec in workouts.items():
        if isinstance(spec, dict) and "archetype" in spec:
            extra = set(spec) - _ARCHETYPE_KEYS
            if extra:
                errs.append(f"workouts.{k}: unexpected fields for archetype workout: {', '.join(sorted(extra))}.")
                continue
            try:
                out_workouts[k] = calendar.build_archetype(
                    str(spec["archetype"]),
                    spec.get("level", 1),
                    minutes=spec.get("minutes"),
                    erg_on=erg_on,
                    name=spec.get("name"),
                    notes=spec.get("notes"),
                )
            except (ValueError, TypeError) as exc:
                errs.append(f"workouts.{k}: {exc}")
        else:
            out_workouts[k] = spec
    return {**raw_content, "workouts": out_workouts}, errs


def parse_plan(athlete_id: int, raw_content: dict, today: date) -> tuple[CoachPlan | None, list[str]]:
    """Expand any curated archetype workout specs and parse raw_content into a CoachPlan."""
    expanded, arch_errs = _expand_archetypes(athlete_id, raw_content, today)
    if arch_errs:
        return None, arch_errs
    try:
        return CoachPlan.model_validate(expanded), []
    except ValidationError as exc:
        return None, _validation_messages(exc)


def check_plan(
    athlete_id: int,
    raw_content: dict,
    package: dict,
    known: set[str],
    today: date,
) -> tuple[CoachPlan | None, list[str]]:
    """Validate a coach plan dict against window, basis, figures and calendar.preview.

    Returns (parsed CoachPlan or None, list of plain-sentence problems).
    """
    coach_plan, parse_errs = parse_plan(athlete_id, raw_content, today)
    if parse_errs or coach_plan is None:
        return None, parse_errs

    problems: list[str] = []
    win_start, win_end = calendar.window(today)
    if coach_plan.window.from_ < win_start:
        problems.append(f"Plan window cannot start before {win_start.isoformat()}.")
    if coach_plan.window.to > win_end:
        problems.append(f"Plan window cannot end after {win_end.isoformat()}.")

    max_weeks = MAX_WEEKS + 1 if today.weekday() >= 4 else MAX_WEEKS
    if len(coach_plan.weeks) > max_weeks:
        problems.append(f"A plan can cover at most {max_weeks} weeks.")

    ride_ids = _package_ride_ids(package)
    for week in coach_plan.weeks:
        week_end = week.start + timedelta(days=6)
        label = f"Week starting {week.start.isoformat()}"
        problems.extend(_checks.voice_problems(f"week {week.start.isoformat()} reason", week.reason, known))
        if (
            week.start > win_end
            or week_end < win_start
            or week.start > coach_plan.window.to
            or week_end < coach_plan.window.from_
        ):
            problems.append(f"{label} lies outside the plan window.")

        if isinstance(week.basis, RideBasis):
            if week.basis.ride not in ride_ids:
                problems.append(f"{label} cites ride {week.basis.ride}, which is not in the last 6 weeks of rides.")
            if not week.figures:
                problems.append(f"{label} must cite at least one figure from the package.")
            else:
                problems.extend(_checks._figures(label, week.figures, known))
        else:
            if ride_ids:
                problems.append(
                    f"{label} uses typical_week, which is only allowed when there is no ride in the last 6 weeks."
                )
            if week.figures:
                problems.extend(_checks._figures(label, week.figures, known))

    for change in coach_plan.changes:
        if isinstance(change, AddChange | MoveChange) and not _in_listed_weeks(change.date, coach_plan):
            problems.append(f"Change on {change.date.isoformat()} does not fall within a week listed by the plan.")

    try:
        cal_plan, _ = _plan.to_calendar_plan(coach_plan)
    except ValidationError as exc:
        problems.extend(_validation_messages(exc))
        return coach_plan, problems

    cal_preview = calendar.preview(athlete_id, cal_plan, today)
    problems.extend(cal_preview.problems)
    for removed in cal_preview.removed:
        if not _in_listed_weeks(removed.date, coach_plan):
            problems.append(
                f"Removed session {removed.session_id} on {removed.date.isoformat()} does not fall within a listed week."
            )
    problems.extend(_week_minutes_and_hard(athlete_id, coach_plan, package, today))
    return coach_plan, problems


def store_plan_card(
    athlete_id: int,
    message_id: int,
    summary: str,
    reason: str,
    coach_plan: CoachPlan,
) -> int:
    """Store a validated plan card and supersede older open plan cards in one transaction."""
    base_change_id = calendar.latest_change_id(athlete_id)
    proposal = _plan.build_proposal(summary, reason, coach_plan, base_change_id)
    with platform.connect() as conn:
        action_id = _store.add_action(athlete_id, message_id, "plan", proposal, conn=conn)
        _store.supersede_open(athlete_id, "plan", exclude_id=action_id, conn=conn)
        return action_id
