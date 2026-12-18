"""Coach chat (D4): the athlete's conversations with the coach outside a ride."""

from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.web import _plan_card
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])


@router.get("/coach")
def coach_page(request: Request, thread: int | None = None):
    me = need_user(request)
    found = coach.thread(me["id"], thread_id=thread) if thread else None
    if found:
        coach.seen(me["id"], found["id"])
        today = datetime.now(athletes.zone(me["id"])).date()
        found = _plan_card.enrich_thread(me["id"], found, today)
    return render(
        request,
        "coach.html",
        me=me,
        chats=coach.chats(me["id"]),
        thread=found,
        has_roadmap=coach.active_roadmap(me["id"]) is not None,
    )


@router.post("/coach")
def coach_post(
    request: Request,
    text: str = Form(""),
    starter: str = Form(""),
    thread: int | None = Form(None),
    kind: str = Form("general"),
):
    me = need_user(request)
    msg = starter.strip() or text
    chat_kind = "plan" if (kind == "plan" or starter.strip()) else "general"
    try:
        thread = coach.chat(me["id"], msg, thread, kind=chat_kind)
    except (coach.CoachError, coach.CoachPaused) as exc:
        flash(request, str(exc))
    return go(f"/coach?thread={thread}#end" if thread else "/coach")
