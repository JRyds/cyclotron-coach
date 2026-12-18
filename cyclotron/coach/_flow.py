"""Coaching an activity: Get coaching, the questions and answers, the note and replies (D3 section 7.1).

1. Get coaching. An open heart-rate check is answered first (annex C.11.7, changed by JP on 11 Dec).
2. The check call returns questions (each with what its answer changes) or the note.
3. Answers (any skipped), then the note call. 4. Reply checks before anything is saved; one retry.
5. Replies continue the thread; a reply that changes the reading saves a new note version.
"""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks, _client, _package, _plan_checks, _store
from cyclotron.coach._client import BadReply
from cyclotron.coach._schema import Action, Check, Note, Reply
from cyclotron.platform import api as platform

TRIES = 2  # D3 Choice: a failing reply is retried once
MAX_LENGTH = 2000  # v1 coach_messages: the most an athlete's message or answer keeps
PLAN_CUTOFF_MESSAGE = "The coach ran out of room. Ask for one week."


class CoachError(Exception):
    """Coaching can't go ahead. The message is plain English for the athlete."""


def ask(
    athlete_id: int,
    kind: str,
    stage: str,
    day: date,
    package: dict,
    msgs: list[dict],
    shape,
    problems,
    *,
    allow_plan: bool = False,
):
    """One coach call with its reply checked; retried once. Returns (reply, package id, call id)."""
    content, rendered = _package.request(athlete_id, day, package, msgs, stage)
    known = _checks.paths(_package.athlete_part(athlete_id, day)) | _checks.paths(package)
    is_plan_capable = allow_plan and _client.plan_capable(kind)
    reply_tokens = _client.PLAN_REPLY_TOKENS if is_plan_capable else _client.REPLY_TOKENS
    modules = _package.modules_for(
        kind, athlete_id=athlete_id, package=package, msgs=msgs, allow_plan=allow_plan, day=day
    )
    sys_blocks = _package.system(kind, athlete_id=athlete_id, modules=modules)
    sent = content
    tried: list[tuple[int, bool]] = []
    for attempt in range(TRIES):
        call_id: int | None = None
        try:
            reply, call_id = _client.call(athlete_id, kind, sys_blocks, sent, shape, reply_tokens=reply_tokens)
            found = problems(reply, package, known)
        except BadReply as exc:
            if exc.call_id is not None:
                call_id = exc.call_id
            if is_plan_capable and exc.stop_reason == "max_tokens":
                raise CoachError(PLAN_CUTOFF_MESSAGE) from None
            found = [str(exc)]
        if not found:
            package_id = _store.save_package(
                athlete_id, {"stage": stage, "modules": modules, "package": package}, rendered
            )
            if call_id is not None:
                tried.append((call_id, False))
            _store.link_calls_to_package(athlete_id, package_id, tried)
            return reply, package_id, call_id
        if call_id is not None:
            tried.append((call_id, True))
            _store.mark_call_refused(athlete_id, call_id)
        platform.log(athlete_id, "coach", "warning", f"Coach {kind} reply refused (try {attempt + 1}): "
                     + "; ".join(found), "coach")  # fmt: skip
        # the retry says what was wrong, so the coach fixes that rather than guessing again
        sent = [*content, {"type": "text", "text": "The app refused your last reply: " + "; ".join(found)
                           + ". Send the whole reply again with that fixed."}]  # fmt: skip
    if tried:
        rows = _store.calls_by_ids(athlete_id, [cid for cid, _ in tried])
        inp = sum(r.get("input_tokens") or 0 for r in rows)
        crd = sum(r.get("cache_read_tokens") or 0 for r in rows)
        cwr = sum(r.get("cache_write_tokens") or 0 for r in rows)
        out = sum(r.get("output_tokens") or 0 for r in rows)
        total = inp + crd + cwr + out
        platform.log(
            athlete_id,
            "coach",
            "warning",
            f"Coach {kind} call failed after {len(rows)} tries: {total:,} tokens "
            f"({inp:,} in, {crd:,} cache read, {cwr:,} cache write, {out:,} out)",
            "coach",
        )
    raise CoachError("The coach's reply failed the app's checks twice, so nothing was saved. Press the button again. "
                     f"What was wrong: {'; '.join(found)[:300]}")  # fmt: skip


def processed(athlete_id: int, item: dict) -> bool:
    """True when the activity's figures were worked out, as one session (v1 coach_package.supported)."""
    found = analysis.bundle(athlete_id, item["id"])
    return bool(found) and not found[0].get("error") and item.get("sessions") == 1


def why_not(athlete_id: int, item: dict | None) -> str | None:
    """Why the activity can't be coached yet, or None when it can. What the athlete set out to do is optional."""
    if item is None:
        return "Activity not found."
    if not processed(athlete_id, item):
        return "CycloTron can't coach this activity: its figures couldn't be worked out."
    check = analysis.hr_check(athlete_id, item["id"])
    if check is not None and check.open:
        return "Answer the heart-rate question first: it tells the coach whether something was going on."
    return None


def _allow_plan(athlete_id: int) -> bool:
    return athletes.coach_settings(athlete_id)["input_level"] == "suggestions"


def save_action(athlete_id: int, message_id: int, action: Action) -> int:
    """Store an action card; plan cards go through store_plan_card (with base_change_id and superseding)."""
    if action.kind == "plan":
        coach_plan, errs = _plan_checks.parse_plan(athlete_id, action.content, _package.today(athlete_id))
        if errs or coach_plan is None:
            raise ValueError("; ".join(errs) or "Invalid plan.")
        return _plan_checks.store_plan_card(athlete_id, message_id, action.summary, action.reason, coach_plan)
    return _store.add_action(athlete_id, message_id, action.kind, action.model_dump())


def _save_note(athlete_id: int, thread_id: int, item: dict, note: Note, package_id: int, call_id: int) -> int:
    body = note.model_dump(exclude={"action"})
    message_id = _store.add_message(athlete_id, thread_id, "coach", "note", note.headline, body, package_id, call_id,
                                    _package.sources(athlete_id, item["id"]))  # fmt: skip
    if note.action:
        save_action(athlete_id, message_id, note.action)
    platform.log(athlete_id, "coach", "ok", f"Coach note written for activity {item['id']}", "coach")
    return message_id


def _context(athlete_id: int, activity_id: int):
    item = activities.get(athlete_id, activity_id)
    reason = why_not(athlete_id, item)
    if reason:
        raise CoachError(reason)
    thread_id = _store.thread_for(athlete_id, "activity", activity_id)
    day = date.fromisoformat(item["local_date"])
    package = _package.activity_package(athlete_id, item)
    if _allow_plan(athlete_id):
        package["plan"] = _package.plan_part(athlete_id, _package.today(athlete_id))
    return item, thread_id, package, day


def open_questions(msgs: list[dict]) -> list[dict]:
    """The questions asked since the last note or answer, still waiting."""
    waiting = []
    for m in msgs:
        if m["kind"] == "question":
            waiting.append(m)
        elif m["kind"] in ("answer", "note"):
            waiting = []
    return waiting


def answered_without_note(msgs: list[dict]) -> bool:
    """Answers are in but no note came after them (the note call failed): the next step is the note, not a new
    check."""
    kinds = [m["kind"] for m in msgs if m["kind"] in ("answer", "note")]
    return bool(kinds) and kinds[-1] == "answer"


def _active_messages(athlete_id: int, thread_id: int) -> list[dict]:
    msgs = _store.messages(athlete_id, thread_id)
    cutoff = athletes.profile_start(athlete_id)
    return [m for m in msgs if m["created_utc"] >= cutoff] if cutoff else msgs


def start(athlete_id: int, activity_id: int) -> str:
    """Get coaching: the check call. Returns "questions" or "note"."""
    item, thread_id, package, day = _context(athlete_id, activity_id)
    msgs = _active_messages(athlete_id, thread_id)
    if open_questions(msgs):
        raise CoachError("The coach's questions are waiting: answer them, or write the note without answers.")
    if answered_without_note(msgs):
        answer(athlete_id, activity_id, {})
        return "note"

    def problems(reply: Check, pkg: dict, known: set[str]) -> list[str]:
        return _checks.check(reply, pkg, known, athlete_id, day)

    reply, package_id, call_id = ask(
        athlete_id, "check", "check", day, package, msgs, Check, problems, allow_plan=_allow_plan(athlete_id)
    )
    if reply.note is not None:
        _save_note(athlete_id, thread_id, item, reply.note, package_id, call_id)
        return "note"
    for q in reply.questions:
        _store.add_message(athlete_id, thread_id, "coach", "question", q.question, {"changes": q.changes},
                           package_id, call_id)  # fmt: skip
    return "questions"


def answer(athlete_id: int, activity_id: int, answers: dict[int, str]) -> None:
    """The athlete's answers by question message id (blank ones skipped), then the note call."""
    item, thread_id, package, day = _context(athlete_id, activity_id)
    waiting = {m["id"]: m for m in open_questions(_active_messages(athlete_id, thread_id))}
    for qid, q in waiting.items():
        said = (answers.get(qid) or "").strip()[:MAX_LENGTH] or None
        _store.add_message(athlete_id, thread_id, "athlete", "answer", said or "(skipped)", {"question": q["text"]})
    msgs = _active_messages(athlete_id, thread_id)
    reply, package_id, call_id = ask(
        athlete_id,
        "note",
        "note",
        day,
        package,
        msgs,
        Note,
        lambda n, pkg, known: _checks.note(n, pkg, known, athlete_id, day),
        allow_plan=_allow_plan(athlete_id),
    )
    _save_note(athlete_id, thread_id, item, reply, package_id, call_id)


def write_again(athlete_id: int, activity_id: int) -> None:
    """A new note from a fresh package when the old one is out of date; the old one is kept."""
    answer(athlete_id, activity_id, {})


def reply(athlete_id: int, activity_id: int, text: str) -> None:
    """The athlete writes back on an activity; the coach answers, and may rewrite the note."""
    text = (text or "").strip()[:MAX_LENGTH]
    if not text:
        raise CoachError("Write something for the coach first.")
    item, thread_id, package, day = _context(athlete_id, activity_id)
    said = {"role": "athlete", "kind": "reply", "text": text, "body": None, "created_utc": platform.utc_now()}
    msgs = [*_active_messages(athlete_id, thread_id), said]
    answer_, package_id, call_id = ask(
        athlete_id,
        "reply",
        "reply",
        day,
        package,
        msgs,
        Reply,
        lambda r, pkg, known: _checks.reply(r, pkg, known, "reply", athlete_id, day, call_kind="reply"),
        allow_plan=_allow_plan(athlete_id),
    )
    _store.add_message(athlete_id, thread_id, "athlete", "reply", text)  # kept only once the coach has answered
    platform.log(athlete_id, "coach", "ok", f"Coach answered a reply on activity {activity_id}", "coach")
    message_id = _store.add_message(athlete_id, thread_id, "coach", "reply", answer_.text,
                                    {"figures": answer_.figures}, package_id, call_id)  # fmt: skip
    if answer_.action:
        save_action(athlete_id, message_id, answer_.action)
    if answer_.note:
        _save_note(athlete_id, thread_id, item, answer_.note, package_id, call_id)
