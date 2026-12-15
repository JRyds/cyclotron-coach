"""Activities list and the activity (coaching) page (D4): what the athlete set out to do, RPE and feel when the
Edge didn't record them,
notes, Get coaching, the coach's questions, the note and the conversation, with What the coach saw."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.coach import api as coach
from cyclotron.web import _rows
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
CONNECT = "https://connect.garmin.com/modern/activity/"  # Open in Garmin Connect (D4)
# The intent button outlined as a hint, from the kind of ride the data shows (analysis.kind).
HINTS = {"easy": "easy", "endurance": "steady", "tempo": "hard", "sweet_spot": "hard", "threshold": "hard",
         "vo2max": "hard", "anaerobic": "hard", "mixed": "unstructured"}  # fmt: skip


def _np(athlete_id: int, activity_id: int):
    found = analysis.bundle(athlete_id, activity_id)
    return ((found[0].get("cycling") or {}).get("np_w")) if found else None


@router.get("/activities")
def activities_page(request: Request, hidden: int = 0, sport: str = ""):
    me = need_user(request)
    if sport and sport not in _rows.LIST_SPORTS and sport != "other":
        return go("/activities")
    rows = [_rows.row(a) for a in with_state(me["id"], activities.list(me["id"], hidden=bool(hidden)))
            if _rows.in_filter(a["sport"], sport)]  # fmt: skip
    return render(request, "activities.html", me=me, rows=rows, hidden=bool(hidden), sport=sport,
                  filters=_rows.FILTERS)  # fmt: skip


def with_state(athlete_id: int, items: list[dict]) -> list[dict]:
    """Each activity with its NP (rides) and coaching state, for the list rows (Activities and Home)."""
    out = []
    for item in items:
        t = coach.thread(athlete_id, activity_id=item["id"])
        status = "Coach note" if t and t["has_note"] else "Coach asked" if t and t["questions"] else ""
        out.append({**item, "np": _np(athlete_id, item["id"]) if item["sport"] == "cycling" else None,
                    "status": status})  # fmt: skip
    return out


def _item(me: dict, activity_id: int) -> dict:
    item = activities.get(me["id"], activity_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Activity not found.")
    return item


@router.get("/activities/{activity_id}")
def activity_page(request: Request, activity_id: int):
    me = need_user(request)
    item = _item(me, activity_id)
    t = coach.thread(me["id"], activity_id=activity_id)
    if t:
        coach.seen(me["id"], t["id"])
    given = activities.get_input(me["id"], activity_id)
    kind = analysis.kind(me["id"], activity_id) if item["sport"] == "cycling" else None
    hint = HINTS.get(kind)
    sport_label, noun = _rows.sport_words(item.get("sport"))
    return render(request, "activity.html", me=me, item=item, given=given, sport_label=sport_label, noun=noun,
                  intent_name=activities.LABEL_NAMES.get(given.get("label"), "Not said"), thread=t,
                  why_not=coach.why_not(me["id"], item), hr_check=analysis.hr_check(me["id"], activity_id),
                  intents=activities.INTENTS, tests=activities.TESTS, test_keys=[k for k, _, _ in activities.TESTS],
                  hint=hint, hint_name=dict((k, n) for k, n, _ in activities.INTENTS).get(hint, "").lower(),
                  feel_choices=activities.FEEL_CHOICES, connect=CONNECT, note_max=activities.CHECK_NOTE_MAX)  # fmt: skip


@router.post("/activities/{activity_id}/input")
async def save_input(request: Request, activity_id: int):
    me = need_user(request)
    _item(me, activity_id)
    form = await request.form()
    intent = form.get("intent") or None
    label = (form.get("test") or None) if intent == "test" else intent
    fields = {"label": label, "notes": (form.get("notes") or "").strip() or None}
    for key in ("rpe", "feel"):
        if form.get(key):
            fields[key] = int(form[key])
    try:
        activities.set_input(me["id"], activity_id, **fields)
    except (ValueError, LookupError) as exc:
        flash(request, str(exc))
        return go(f"/activities/{activity_id}")
    if form.get("then") == "coach":  # one step: save, then coach (JP, 10 Dec)
        return get_coaching(request, activity_id)
    return go(f"/activities/{activity_id}")


@router.post("/activities/{activity_id}/check")
def answer_check(request: Request, activity_id: int, note: str = Form("")):
    me = need_user(request)
    _item(me, activity_id)
    activities.answer_check(me["id"], activity_id, note)
    return go(f"/activities/{activity_id}")


@router.post("/activities/{activity_id}/hide")
def hide(request: Request, activity_id: int, hidden: int = Form(1), back: str = Form("")):
    me = need_user(request)
    activities.hide(me["id"], activity_id, bool(hidden))
    if back.startswith("/") and not back.startswith("//"):
        return go(back)
    return go("/activities" if hidden else f"/activities/{activity_id}")


def _coach(request: Request, activity_id: int, work) -> object:
    try:
        work()
    except (coach.CoachError, coach.CoachPaused) as exc:
        flash(request, str(exc))
    return go(f"/activities/{activity_id}#coach")


@router.post("/activities/{activity_id}/coach")
def get_coaching(request: Request, activity_id: int):
    me = need_user(request)
    t = coach.thread(me["id"], activity_id=activity_id)
    if t and t["note_stale"]:
        return _coach(request, activity_id, lambda: coach.write_again(me["id"], activity_id))
    return _coach(request, activity_id, lambda: coach.start(me["id"], activity_id))


@router.post("/activities/{activity_id}/answers")
async def answers(request: Request, activity_id: int):
    me = need_user(request)
    form = await request.form()
    said = {} if form.get("send") == "anyway" else {int(k[2:]): str(v) for k, v in form.items() if k.startswith("q-")}
    return _coach(request, activity_id, lambda: coach.answer(me["id"], activity_id, said))


@router.post("/activities/{activity_id}/reply")
def reply(request: Request, activity_id: int, text: str = Form("")):
    me = need_user(request)
    return _coach(request, activity_id, lambda: coach.reply(me["id"], activity_id, text))


@router.post("/cards/{action_id}")
def decide(request: Request, action_id: int, accept: int = Form(...), back: str = Form("/")):
    me = need_user(request, setup_done=False)
    coach.decide(me["id"], action_id, bool(accept))
    flash(request, "Accepted." if accept else "Declined.")
    return go(back if back.startswith("/") and not back.startswith("//") else "/")


@router.get("/saw/{package_id}")
def saw(request: Request, package_id: int, back: str = ""):
    me = need_user(request)
    found = coach.what_the_coach_saw(me["id"], package_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Not found.")
    safe_back = back if back.startswith("/") and not back.startswith("//") else "/activities"
    back_label = (
        "Coach"
        if safe_back.startswith("/coach")
        else "Activity"
        if safe_back.startswith("/activities/")
        else "Activities"
    )
    return render(request, "saw.html", me=me, package=found, back=safe_back, back_label=back_label)
