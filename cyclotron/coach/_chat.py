"""Coach chat, the first-login chat and the action cards (D3 section 7.1 step 6, D4 action cards)."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _package, _roadmap, _store
from cyclotron.coach._flow import MAX_LENGTH, CoachError, ask, save_action
from cyclotron.coach._schema import Reply
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends

KICKOFF = "Start onboarding."  # v1 onboarding: the athlete's first turn that opens the chat


def _talk(
    athlete_id: int,
    call_kind: str,
    stage: str,
    thread_id: int,
    text: str,
    *,
    allow_plan: bool = False,
) -> int:
    day = _package.today(athlete_id)
    said = {"role": "athlete", "kind": "chat", "text": text, "body": None, "created_utc": platform.utc_now()}
    cutoff = athletes.profile_start(athlete_id)
    prev = _store.messages(athlete_id, thread_id)
    if cutoff:
        prev = [m for m in prev if m["created_utc"] >= cutoff]
    msgs = [*prev, said]
    package = _package.general_package(athlete_id, day)
    if allow_plan:
        package["plan"] = _package.plan_part(athlete_id, day)
    reply, package_id, call_id = ask(
        athlete_id,
        call_kind,
        stage,
        day,
        package,
        msgs,
        Reply,
        lambda r, pkg, known: _checks.reply(r, pkg, known, stage, athlete_id, day, call_kind=call_kind),
        allow_plan=allow_plan,
    )
    _store.add_message(athlete_id, thread_id, "athlete", "chat", text)  # kept only once the coach has answered
    platform.log(athlete_id, "coach", "ok", f"Coach answered in the {call_kind} chat", "coach")
    body = {"figures": reply.figures, "choices": reply.choices, "questions": reply.questions}
    if reply.question_choices:
        body["question_choices"] = reply.question_choices
    message_id = _store.add_message(athlete_id, thread_id, "coach", "chat", reply.text, body, package_id, call_id)
    if reply.action:
        save_action(athlete_id, message_id, reply.action)
    return message_id


def new_plan_thread(athlete_id: int) -> int:
    """Open a new empty planning thread for the athlete (no coach call, no cost)."""
    return _store.new_thread(athlete_id, "plan")


def chat(athlete_id: int, text: str, thread_id: int | None = None, kind: str = "general") -> int:
    """A message in Coach chat: anything not about one ride. A new conversation unless a thread is given.
    Returns the thread id."""
    if kind not in ("general", "plan"):
        raise ValueError(f"Unknown chat kind: {kind}")
    text = (text or "").strip()[:MAX_LENGTH]
    if not text:
        raise CoachError("Write something for the coach first.")
    row = _store.thread_row(athlete_id, thread_id) if thread_id is not None else None
    if row is None:
        thread_id = _store.new_thread(athlete_id, kind)
        thread_kind = kind
    else:
        thread_kind = row["kind"]
    is_plan_thread = thread_kind == "plan"
    call_kind = "plan" if is_plan_thread else "chat"
    allow_plan = is_plan_thread or athletes.coach_settings(athlete_id)["input_level"] == "suggestions"
    _talk(athlete_id, call_kind, "chat", thread_id, text, allow_plan=allow_plan)
    return thread_id


def onboarding(athlete_id: int, text: str | None = None) -> int:
    """The first-login goals chat, ending in the coach profile for the athlete to confirm (annex C.16, E.23).
    Returns the thread id."""
    thread_id = _store.thread_for(athlete_id, "onboarding")
    _talk(athlete_id, "onboarding", "onboarding", thread_id, (text or "").strip()[:MAX_LENGTH] or KICKOFF)
    return thread_id


def decide(athlete_id: int, action_id: int, accept: bool) -> bool:
    """Accept or Decline on an action card. Nothing changes without Accept; every card and answer is kept."""
    cutoff = athletes.profile_start(athlete_id)
    if cutoff:
        _store.supersede_before(athlete_id, cutoff)
    found = next((a for a in _store.actions(athlete_id, "open") if a["id"] == action_id), None)
    if found is None:
        return False
    if accept:
        if found["kind"] == "plan":
            _apply_plan(athlete_id, action_id, found["proposal"])
        else:
            _apply(athlete_id, found["kind"], found["proposal"]["content"], action_id)
    _store.decide(athlete_id, action_id, "accepted" if accept else "declined")
    platform.log(athlete_id, "coach", "ok", f"Coach {found['kind']} card {'accepted' if accept else 'declined'}",
                 "coach")  # fmt: skip
    return True


def _apply_plan(athlete_id: int, action_id: int, proposal: dict) -> None:
    today = _package.today(athlete_id)
    plan_data = proposal["content"]["plan"]
    base_change_id = proposal["base_change_id"]
    try:
        calendar.accept(athlete_id, plan_data, today, action_id, base_change_id)
    except calendar.Stale as exc:
        _store.decide(athlete_id, action_id, "superseded")
        platform.log(athlete_id, "coach", "ok", "Coach plan card superseded (calendar changed)", "coach")
        raise CoachError(str(exc)) from exc
    except calendar.Refused as exc:
        _store.decide(athlete_id, action_id, "superseded")
        platform.log(athlete_id, "coach", "ok", "Coach plan card superseded (plan refused)", "coach")
        detail = " ".join(exc.problems) if exc.problems else "This plan can no longer be applied."
        raise CoachError(f"{detail} Ask the coach again.") from exc


def _apply(athlete_id: int, kind: str, content: dict, action_id: int) -> None:
    if kind == "coach_profile":
        content = dict(content)
        existing = athletes.coach_profile(athlete_id)
        if existing and existing.get("schema_version", 1) < 2 and any(k in athletes.V2_SECTIONS for k in content):
            athletes.migrate_coach_profile(athlete_id)
            existing = athletes.coach_profile(athlete_id)
        if isinstance(content.get("preferences"), dict) and not content["preferences"].get("intensity_mix"):
            prefs = (existing or {}).get("sections", {}).get("preferences") or {}
            if prefs.get("intensity_mix"):
                content["preferences"] = {**content["preferences"], "intensity_mix": prefs["intensity_mix"]}
        source = "onboarding" if existing is None else "coach"
        athletes.save_coach_profile(athlete_id, content, source, confirmed=True)
    elif kind == "intensity_mix":
        athletes.save_profile(athlete_id, intensity_mix=content["mix"])
    elif kind == "roadmap":
        _roadmap.save(athlete_id, content, action_id=action_id)
    elif kind == "break":
        trends.mark_break(athlete_id, date.fromisoformat(content["start"]), date.fromisoformat(content["end"]),
                          content["kind"], content.get("notes"))  # fmt: skip
    elif kind == "test" and content.get("date") and content.get("workout"):
        today = _package.today(athlete_id)
        one_add = _checks._test_plan(content["date"], content["workout"], today)
        base_change_id = calendar.latest_change_id(athlete_id)
        try:
            calendar.accept(athlete_id, one_add, today, action_id, base_change_id)
        except calendar.Stale as exc:
            _store.decide(athlete_id, action_id, "superseded")
            platform.log(athlete_id, "coach", "ok", "Coach test card superseded (calendar changed)", "coach")
            raise CoachError(str(exc)) from exc
        except calendar.Refused as exc:
            _store.decide(athlete_id, action_id, "superseded")
            detail = " ".join(exc.problems) if exc.problems else "This test can no longer be scheduled."
            raise CoachError(f"{detail} Ask the coach again.") from exc
