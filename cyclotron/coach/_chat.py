"""Coach chat, the first-login chat and the action cards (D3 section 7.1 step 6, D4 action cards)."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks, _package, _store
from cyclotron.coach._flow import MAX_LENGTH, CoachError, ask
from cyclotron.coach._schema import Reply
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends

KICKOFF = "Start onboarding."  # v1 onboarding: the athlete's first turn that opens the chat


def _talk(athlete_id: int, kind: str, thread_id: int, text: str) -> int:
    day = _package.today(athlete_id)
    said = {"role": "athlete", "kind": "chat", "text": text, "body": None, "created_utc": platform.utc_now()}
    msgs = [*_store.messages(athlete_id, thread_id), said]
    package = _package.general_package(athlete_id, day)
    reply, package_id, call_id = ask(athlete_id, kind, kind, day, package, msgs, Reply,
                                     lambda r, pkg, known: _checks.reply(r, pkg, known, kind))  # fmt: skip
    _store.add_message(athlete_id, thread_id, "athlete", "chat", text)  # kept only once the coach has answered
    platform.log(athlete_id, "coach", "ok", f"Coach answered in the {kind} chat", "coach")
    message_id = _store.add_message(athlete_id, thread_id, "coach", "chat", reply.text, {"figures": reply.figures, "choices": reply.choices},
                                    package_id, call_id)  # fmt: skip
    if reply.action:
        _store.add_action(athlete_id, message_id, reply.action.kind, reply.action.model_dump())
    return message_id


def chat(athlete_id: int, text: str, thread_id: int | None = None) -> int:
    """A message in Coach chat: anything not about one ride. A new conversation unless a thread is given.
    Returns the thread id."""
    text = (text or "").strip()[:MAX_LENGTH]
    if not text:
        raise CoachError("Write something for the coach first.")
    if thread_id is None or not _store.thread_row(athlete_id, thread_id):
        thread_id = _store.new_thread(athlete_id, "general")
    _talk(athlete_id, "chat", thread_id, text)
    return thread_id


def onboarding(athlete_id: int, text: str | None = None) -> int:
    """The first-login goals chat, ending in the coach profile for the athlete to confirm (annex C.16, E.23).
    Returns the thread id."""
    thread_id = _store.thread_for(athlete_id, "onboarding")
    _talk(athlete_id, "onboarding", thread_id, (text or "").strip()[:MAX_LENGTH] or KICKOFF)
    return thread_id


def decide(athlete_id: int, action_id: int, accept: bool) -> bool:
    """Accept or Decline on an action card. Nothing changes without Accept; every card and answer is kept."""
    found = next((a for a in _store.actions(athlete_id, "open") if a["id"] == action_id), None)
    if found is None:
        return False
    if accept:
        _apply(athlete_id, found["kind"], found["proposal"]["content"])
    _store.decide(athlete_id, action_id, "accepted" if accept else "declined")
    platform.log(athlete_id, "coach", "ok", f"Coach {found['kind']} card {'accepted' if accept else 'declined'}",
                 "coach")  # fmt: skip
    return True


def _apply(athlete_id: int, kind: str, content: dict) -> None:
    if kind == "coach_profile":
        source = "onboarding" if athletes.coach_profile(athlete_id) is None else "coach"
        athletes.save_coach_profile(athlete_id, content, source, confirmed=True)
    elif kind == "intensity_mix":
        athletes.save_profile(athlete_id, intensity_mix=content["mix"])
    elif kind == "break":
        trends.mark_break(athlete_id, date.fromisoformat(content["start"]), date.fromisoformat(content["end"]),
                          content["kind"], content.get("notes"))  # fmt: skip
    # a test is copied by hand in 2.0 (on the plan in 2.2, on the Edge in 2.3): accepting keeps the card only
