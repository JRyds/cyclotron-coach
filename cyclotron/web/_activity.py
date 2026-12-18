"""Activities list and the activity (coaching) page (D4): what the athlete set out to do, RPE and feel when the
Edge didn't record them,
notes, Get coaching, the coach's questions, the note and the conversation, with What the coach saw."""

from datetime import date, datetime
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.dataprofile import api as dataprofile
from cyclotron.web import _plan_card, _ride_chart, _ride_sets, _ride_tables, _rows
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


def _here(request: Request, activity_id: int, anchor: str = "") -> str:
    """The activity page after a save. A page opened from the Calendar (?from=calendar) keeps its Calendar back link:
    the form's page is the request's Referer, which still carries it."""
    query = urlparse(request.headers.get("referer", "")).query
    keep = "?from=calendar" if parse_qs(query).get("from") == ["calendar"] else ""
    return f"/activities/{activity_id}{keep}{anchor}"


def _item(me: dict, activity_id: int) -> dict:
    item = activities.get(me["id"], activity_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Activity not found.")
    return item


COMPARE = {"6w": "6 weeks", "90d": "90 days", "all": "All time"}


def ride_view(athlete_id: int, item: dict) -> dict:
    """What the page shows besides coaching: header figures, map and chart, and the Stats, Zones, Power curve,
    Efforts and Laps tabs. Only what is already stored; a tab with nothing to show is left out."""
    found = analysis.bundle(athlete_id, item["id"])
    bundle = found[0] if found else None
    part = (item.get("parts") or [None])[0]
    indoor = bool(item.get("indoor"))
    weight = ((bundle or {}).get("cycling") or {}).get("weight_used_kg")
    used = (bundle or {}).get("values_used") or {}
    chart = (
        _ride_chart.build(
            activities.streams(athlete_id, item["id"]), weight, indoor, used.get("ftp"), used.get("max_hr")
        )
        if bundle
        else None
    )
    given = item.get("input") or {}
    shown = {**item, "food_kj": activities.food_kj(item.get("food_kcal")),
             "input": {**given, "feel_name": dict(activities.FEEL_CHOICES).get(given.get("feel"))}}  # fmt: skip
    main, more = _ride_tables.stats(shown, bundle)
    hr_zones, power_zones = _ride_tables.zones(bundle)
    earlier = {}
    if bundle and bundle.get("cycling") and bundle["cycling"].get("best_power"):
        records = dataprofile.as_of(athlete_id, date.fromisoformat(item["local_date"])).get("records") or {}
        earlier = {k: records[k] for k in COMPARE if records.get(k)}
    curve = _ride_tables.curve(bundle, weight, earlier)
    efforts = _ride_tables.efforts(bundle)
    laps = _ride_tables.laps(part, item, bundle)
    sets = _ride_sets.build(part)
    has_efforts = bool(
        efforts["list"] or efforts["z2"] or efforts["climbs"] or efforts["durability"] or efforts["breakdown"]
    )
    tabs = [(k, name) for k, name, show in (
        ("stats", "Stats", bool(main)), ("zones", "Zones", bool(hr_zones or power_zones)),
        ("curve", "Power curve", bool(curve)), ("efforts", "Efforts", has_efforts),
        ("laps", "Intervals" if (part or {}).get("has_workout") else "Laps", bool(laps["rows"])),
        ("sets", "Sets", bool(sets))) if show]  # fmt: skip
    return {"header": _ride_tables.header(item, bundle), "chart": chart, "tabs": tabs, "stats": main, "more_stats": more,
            "hr_zones": hr_zones, "power_zones": power_zones, "curve": curve, "compare": {k: COMPARE[k] for k in earlier},
            "efforts": efforts, "laps": laps, "sets": sets, "execution": _ride_tables.execution(bundle), "devices": _ride_tables.devices(bundle),
            "used": used, "zone_note": bundle is not None}  # fmt: skip


@router.get("/activities/{activity_id}")
def activity_page(request: Request, activity_id: int):
    me = need_user(request)
    item = _item(me, activity_id)
    # Opened from the Calendar: the back link goes to that month (from=calendar); otherwise to Activities.
    from_calendar = request.query_params.get("from") == "calendar"
    back_href = f"/calendar?view=month&date={item['local_date']}" if from_calendar else "/activities"
    back_label = "Calendar" if from_calendar else "Activities"
    t = coach.thread(me["id"], activity_id=activity_id)
    if t:
        coach.seen(me["id"], t["id"])
        today = datetime.now(athletes.zone(me["id"])).date()
        t = _plan_card.enrich_thread(me["id"], t, today)
    given = activities.get_input(me["id"], activity_id)
    kind = analysis.kind(me["id"], activity_id) if item["sport"] == "cycling" else None
    hint = HINTS.get(kind)
    sport_label, noun = _rows.sport_words(item.get("sport"))
    return render(request, "activity.html", me=me, item=item, given=given, back_href=back_href, back_label=back_label, sport_label=sport_label, noun=noun,
                  intent_name=activities.LABEL_NAMES.get(given.get("label"), "Not said"), thread=t,
                  why_not=coach.why_not(me["id"], item), hr_check=analysis.hr_check(me["id"], activity_id),
                  intents=activities.INTENTS, tests=activities.TESTS, test_keys=[k for k, _, _ in activities.TESTS],
                  hint=hint, hint_name=dict((k, n) for k, n, _ in activities.INTENTS).get(hint, "").lower(),
                  feel_choices=activities.FEEL_CHOICES, ride=ride_view(me["id"], item), connect=CONNECT, note_max=activities.CHECK_NOTE_MAX)  # fmt: skip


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
        return go(_here(request, activity_id))
    if form.get("then") == "coach":  # one step: save, then coach (JP, 10 Dec)
        return get_coaching(request, activity_id)
    return go(_here(request, activity_id))


@router.post("/activities/{activity_id}/check")
def answer_check(request: Request, activity_id: int, note: str = Form("")):
    me = need_user(request)
    _item(me, activity_id)
    activities.answer_check(me["id"], activity_id, note)
    return go(_here(request, activity_id))


@router.post("/activities/{activity_id}/hide")
def hide(request: Request, activity_id: int, hidden: int = Form(1), back: str = Form("")):
    me = need_user(request)
    activities.hide(me["id"], activity_id, bool(hidden))
    if back.startswith("/") and not back.startswith("//"):
        return go(back)
    return go("/activities" if hidden else _here(request, activity_id))


def _coach(request: Request, activity_id: int, work) -> object:
    try:
        work()
    except (coach.CoachError, coach.CoachPaused) as exc:
        flash(request, str(exc))
    return go(_here(request, activity_id, "#coach"))


@router.post("/activities/{activity_id}/coach")
def get_coaching(request: Request, activity_id: int):
    me = need_user(request)
    t = coach.thread(me["id"], activity_id=activity_id)
    if t and t["has_note"] and (t["note_stale"] or t.get("before_profile_start")):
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
def decide(
    request: Request,
    action_id: int,
    accept: int | None = Form(None),
    back: str = Form("/"),
    then: str = Form(""),
    follow_up: str = Form(""),
    thread: int | None = Form(None),
):
    me = need_user(request, setup_done=False)
    safe_back = back if back.startswith("/") and not back.startswith("//") else "/"
    do_plan = then == "plan" or follow_up == "plan"
    do_accept = True if then == "plan" else bool(accept)
    open_plan = coach.open_plan(me["id"]) if do_accept else None
    try:
        changed = coach.decide(me["id"], action_id, do_accept)
    except coach.CoachError as exc:
        flash(request, str(exc))
        return go(safe_back)
    if changed:
        if do_accept and open_plan and open_plan["id"] == action_id:
            plan_changes = ((open_plan.get("proposal") or {}).get("content") or {}).get("plan", {}).get("changes", [])
            added = sum(1 for c in plan_changes if c.get("kind") == "add")
            flash(request, f"Plan accepted: {added} session{'s' if added != 1 else ''} added.")
            return go("/calendar")
        if do_accept and do_plan:
            rm = coach.active_roadmap(me["id"])
            if rm and rm.get("action_id") == action_id:
                try:
                    tid = coach.chat(
                        me["id"],
                        "Add the next two weeks of workouts from my accepted roadmap to my schedule.",
                        thread,
                        kind="plan",
                    )
                except (coach.CoachError, coach.CoachPaused) as exc:
                    flash(request, f"Roadmap accepted, but couldn't plan the next two weeks: {exc}")
                    return go(safe_back)
                flash(request, "Roadmap accepted. Your next two weeks are ready to review.")
                return go(f"/coach?thread={tid}#end")
        flash(request, "Accepted." if do_accept else "Declined.")
    return go(safe_back)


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
