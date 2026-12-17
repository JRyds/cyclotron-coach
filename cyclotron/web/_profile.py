"""8-step Onboarding wizard (Steps 2–8), Settings > What the coach knows, and Start again."""

import json
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.platform import api as platform
from cyclotron.web import _profile_labels as labels, _profile_v2 as pv2, _sections
from cyclotron.web._common import HELP, flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
STEP_SECTIONS = {2: "week", 3: "other_sessions", 4: "away", 5: "goals_v2", 6: "injuries_v2", 7: "preferences"}


def _draft_path(athlete_id: int) -> Path:
    return platform.data_path() / "onboarding_drafts" / f"{athlete_id}.json"


def _save_draft(athlete_id: int, draft: dict) -> None:
    path = _draft_path(athlete_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(draft), encoding="utf-8")


def _clear_draft(athlete_id: int) -> None:
    path = _draft_path(athlete_id)
    if path.exists():
        path.unlink()


def _today(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _default_draft(athlete_id: int) -> dict:
    cs = athletes.coach_settings(athlete_id)
    return {
        "week": {"days": {}, "trainer": None, "trainer_other": "", "erg": None},
        "other_sessions": {"sessions": []},
        "away": {"ranges": []},
        "goals_v2": {"maintenance": False, "goals": []},
        "injuries_v2": {"has_injury": None, "injuries": []},
        "preferences": {"intensity_mix": "not_sure", "notes": ""},
        "coach_settings": cs,
    }


def _get_draft(athlete_id: int) -> dict:
    base = _default_draft(athlete_id)
    path = _draft_path(athlete_id)
    if path.exists():
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                base.update(stored)
        except (OSError, ValueError):
            pass
    return base


def _parse(
    step: int, form: dict, today: date, existing_starts: set[str] | None = None
) -> tuple[dict, dict | None, list[str]]:
    if step == 2:
        data, errs = pv2.parse_week(form)
        return data, None, errs
    if step == 3:
        data, errs = pv2.parse_other_sessions(form)
        return data, None, errs
    if step == 4:
        data, errs = pv2.parse_away(form, today, existing_starts)
        return data, None, errs
    if step == 5:
        data, errs = pv2.parse_goals(form, today)
        return data, None, errs
    if step == 6:
        data, errs = pv2.parse_injuries(form)
        return data, None, errs
    pref, cs, errs = pv2.parse_preferences(form)
    return pref, cs, errs


def _split_away(away_sec: dict, today: date) -> tuple[list[dict], list[dict]]:
    past, active = [], []
    for r in away_sec.get("ranges") or []:
        try:
            if date.fromisoformat(str(r.get("to_date"))[:10]) < today:
                past.append(r)
            else:
                active.append(r)
        except ValueError:
            active.append(r)
    return past, active


def _step_ctx(me: dict, step: int, draft: dict, errors: list[str], from_review: bool) -> dict:
    title, subtitle = labels.STEP_META[step]
    return {
        "me": me,
        "step": step,
        "title": title,
        "subtitle": subtitle,
        "draft": draft,
        "errors": errors,
        "from_review": from_review,
        "help": HELP,
        **labels.CHOICES_CTX,
    }


@router.get("/setup/profile")
def setup_profile_redirect(request: Request):
    need_user(request)
    return go("/setup/step/2")


@router.get("/setup/step/{step}")
def onboarding_step_page(request: Request, step: int):
    me = need_user(request)
    if step not in range(2, 9):
        return go("/setup/step/2")
    draft = _get_draft(me["id"])
    if step == 8:
        return render(
            request,
            "onboarding/review.html",
            me=me,
            step=8,
            groups=labels.summary_sections(draft),
            errors=[],
        )
    from_review = request.query_params.get("from") == "review"
    return render(request, "onboarding/step.html", **_step_ctx(me, step, draft, [], from_review))


@router.post("/setup/step/{step}")
async def onboarding_step_post(request: Request, step: int):
    me = need_user(request)
    if step not in range(2, 9):
        return go("/setup/step/2")
    today = _today(me["id"])
    draft = _get_draft(me["id"])
    if step == 8:
        changes, errs = {}, []
        for s_num, sec_key in STEP_SECTIONS.items():
            try:
                changes[sec_key] = athletes.check_section(sec_key, draft[sec_key])
            except ValueError as exc:
                errs.append(f"Step {s_num} ({labels.STEP_META[s_num][0]}): {exc}")
        if errs:
            return render(
                request,
                "onboarding/review.html",
                me=me,
                step=8,
                groups=labels.summary_sections(draft),
                errors=errs,
            )
        changes["coach_settings"] = draft["coach_settings"]
        athletes.save_coach_profile(me["id"], changes, "onboarding", confirmed=True)
        mix = changes["preferences"]["intensity_mix"]
        athletes.save_profile(me["id"], intensity_mix=None if mix == "not_sure" else mix)
        pv2.sync_away_breaks(me["id"], changes["away"]["ranges"], today)
        coach.supersede_old_cards(me["id"])
        _clear_draft(me["id"])
        flash(request, "Saved. The coach reads this with every ride and plan.")
        return go("/")

    form = {k: str(v) for k, v in (await request.form()).items()}
    from_review = form.get("from_review") == "1"
    data, cs, errs = _parse(step, form, today)
    sec_key = STEP_SECTIONS[step]
    draft[sec_key] = data
    if cs is not None:
        draft["coach_settings"] = cs
    if errs:
        return render(request, "onboarding/step.html", **_step_ctx(me, step, draft, errs, from_review))
    _save_draft(me["id"], draft)
    return go("/setup/step/8" if from_review else f"/setup/step/{step + 1}")


def _settings_profile_state(athlete_id: int) -> tuple[dict, list[str], list[dict]]:
    athletes.migrate_coach_profile(athlete_id)
    current = athletes.coach_profile(athlete_id)
    sections = dict((current or {}).get("sections") or {})
    state = _default_draft(athlete_id)
    for k in STEP_SECTIONS.values():
        if k in sections:
            state[k] = sections[k]
    past_away, active_away = _split_away(state["away"], _today(athlete_id))
    state["away"] = {"ranges": active_away}
    state["coach_settings"] = athletes.coach_settings(athlete_id)
    return state, pv2.migration_warnings(sections), past_away


def _render_settings_profile(request: Request, me: dict, state: dict, warnings: list[str], step_errors: dict):
    return _sections.page(
        request,
        me,
        "profile",
        draft=state,
        warnings=warnings,
        step_errors=step_errors,
        step_meta=labels.STEP_META,
        help=HELP,
        **labels.CHOICES_CTX,
    )


@router.get("/settings/profile")
def profile_section(request: Request):
    me = need_user(request)
    state, warnings, _ = _settings_profile_state(me["id"])
    return _render_settings_profile(request, me, state, warnings, {})


@router.post("/settings/profile/{step}")
async def save_profile_section(request: Request, step: int):
    me = need_user(request)
    if step not in STEP_SECTIONS:
        return go("/settings/profile")
    today = _today(me["id"])
    state, warnings, past_away = _settings_profile_state(me["id"])
    form = {k: str(v) for k, v in (await request.form()).items()}
    ongoing_starts = {r["from_date"] for r in state["away"]["ranges"]} if step == 4 else None
    data, cs, errs = _parse(step, form, today, ongoing_starts)
    sec_key = STEP_SECTIONS[step]
    if errs:
        state[sec_key] = data
        if cs is not None:
            state["coach_settings"] = cs
        return _render_settings_profile(request, me, state, warnings, {step: errs})
    to_save = data
    if step == 4 and past_away:
        keep_past = past_away[-(max(0, 5 - len(data["ranges"]))) :] if len(data["ranges"]) < 5 else []
        to_save = {"ranges": keep_past + data["ranges"]}
    changes = {sec_key: to_save}
    if cs is not None:
        changes["coach_settings"] = cs
    before = (athletes.coach_profile(me["id"]) or {}).get("version")
    try:
        after = athletes.save_coach_profile(me["id"], changes, "settings", confirmed=True)
    except ValueError as exc:
        state[sec_key] = data
        if cs is not None:
            state["coach_settings"] = cs
        return _render_settings_profile(request, me, state, warnings, {step: [str(exc)]})
    if after == before:
        flash(request, f"No changes in {labels.STEP_META[step][0]}. Earlier coach notes stay active.")
    else:
        if step == 4:
            pv2.sync_away_breaks(me["id"], data["ranges"], today)
        if step == 7:
            mix = data["intensity_mix"]
            athletes.save_profile(me["id"], intensity_mix=None if mix == "not_sure" else mix)
        coach.supersede_old_cards(me["id"])
        flash(request, f"Saved {labels.STEP_META[step][0]}. Earlier coach notes won't be sent any more.")
    return go(f"/settings/profile#sec-{step}")


@router.get("/settings/start-again")
def start_again_page(request: Request):
    me = need_user(request)
    return render(request, "start_again.html", me=me, error=None)


@router.post("/settings/start-again")
def start_again_post(request: Request, confirm: str = Form("")):
    me = need_user(request)
    if confirm.strip() != "START":
        return render(request, "start_again.html", me=me, error="Type START in capitals to confirm.")
    coach.start_again(me["id"], _today(me["id"]))
    _clear_draft(me["id"])
    flash(request, "Cleared. Complete steps 2 to 8 to set up the coach again.")
    return go("/setup/step/2")
