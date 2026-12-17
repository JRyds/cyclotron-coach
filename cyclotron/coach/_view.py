"""Reading threads for the pages, out-of-date notes, and what Home lists under "For you" (D3 7.1 step 7, D4)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import _conditions, _flow, _package, _store
from cyclotron.trends import api as trends

READY_DAYS = 7  # the activity look-back D3 chose for sync (section 3): newer rides are offered for coaching


def thread(athlete_id: int, activity_id: int | None = None, thread_id: int | None = None) -> dict | None:
    """A thread with its messages, each note marked stale when what it rests on has changed, and its cards."""
    if activity_id is not None:
        thread_id = _store.thread_for(athlete_id, "activity", activity_id, create=False)
    row = _store.thread_row(athlete_id, thread_id) if thread_id else None
    if row is None:
        return None
    cutoff = athletes.profile_start(athlete_id)
    if cutoff:
        _store.supersede_before(athlete_id, cutoff)
    msgs = _store.messages(athlete_id, row["id"])
    cards: dict[int, list] = {}
    for a in _store.actions(athlete_id):
        cards.setdefault(a["message_id"], []).append(a)
    current = _package.sources(athlete_id, row["activity_id"]) if row["kind"] == "activity" else None
    notes = [m for m in msgs if m["kind"] == "note"]
    for m in msgs:
        m["actions"] = cards.get(m["id"], [])
        if m["kind"] == "note" and m["package_id"]:
            sent = (_store.package(athlete_id, m["package_id"]) or {}).get("sections", {}).get("package") or {}
            m["conditions"] = _conditions.table(sent)
            m["tables"] = _conditions.placed(sent, m["body"] or {})
        m["superseded"] = m["kind"] == "note" and m is not notes[-1]
        m["stale"] = bool(m["stale"]) or m["superseded"]
    if notes and current is not None and notes[-1]["sources"] != current:
        notes[-1]["stale"] = True
    _pair(msgs)
    before_start = bool(cutoff and msgs and all(m["created_utc"] < cutoff for m in msgs))
    return {**row, "messages": msgs, "questions": _flow.open_questions(msgs), "has_note": bool(notes),
            "note_stale": bool(notes) and notes[-1]["stale"], "note_due": _flow.answered_without_note(msgs),
            "before_profile_start": before_start, "profile_start_utc": cutoff}  # fmt: skip


def _pair(msgs: list[dict]) -> None:
    """Each answered question gets its answer (v1 _coach_thread: question, why it's asked, then the answer under it);
    the answers it took are marked paired so the page doesn't show them twice. Open questions are marked open: the
    page shows them only in the answer form."""
    asked: list[dict] = []
    for m in msgs:
        m["answer"], m["paired"], m["open"] = None, False, False
        if m["kind"] == "question":
            asked.append(m)
        elif m["kind"] == "answer" and asked:
            q = asked.pop(0)
            q["answer"], m["paired"] = m, True
        elif m["kind"] == "note":
            asked = []
    for q in asked:
        q["open"] = True


def thread_id(athlete_id: int, kind: str) -> int | None:
    """The athlete's newest thread of a kind (onboarding, general), or None."""
    return _store.thread_for(athlete_id, kind, create=False)


def chats(athlete_id: int) -> list[dict]:
    """Coach chat conversations, newest first, each with its opening words and display title."""
    cutoff = athletes.profile_start(athlete_id)
    out = []
    for row in _store.threads(athlete_id, ("general", "plan")):
        msgs = _store.messages(athlete_id, row["id"])
        first = msgs[0]["text"] if msgs else ""
        title = (f"Plan ahead: {first}" if first else "Plan ahead") if row["kind"] == "plan" else first
        before_start = bool(cutoff and msgs and all(m["created_utc"] < cutoff for m in msgs))
        out.append({**row, "first": first, "title": title, "count": len(msgs), "before_profile_start": before_start})
    return out


def open_plan(athlete_id: int) -> dict | None:
    """The athlete's open plan card with its coach message, or None."""
    cutoff = athletes.profile_start(athlete_id)
    if cutoff:
        _store.supersede_before(athlete_id, cutoff)
    cards = _store.open_actions(athlete_id, "plan")
    if not cards:
        return None
    card = cards[-1]
    return {**card, "message": _store.message_row(athlete_id, card["message_id"])}


def seen(athlete_id: int, thread_id: int) -> None:
    _store.mark_seen(athlete_id, thread_id)


# Anthropic price list, read 17 Dec 2026: USD per million tokens for claude-opus-5-5 only.
OPUS_55_USD_PER_M = {"model": "claude-opus-5-5", "input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0}


def _call_totals(calls: list[dict]) -> dict | None:
    if not calls:
        return None
    inp = sum(c.get("input_tokens") or 0 for c in calls)
    crd = sum(c.get("cache_read_tokens") or 0 for c in calls)
    cwr = sum(c.get("cache_write_tokens") or 0 for c in calls)
    out = sum(c.get("output_tokens") or 0 for c in calls)
    cost_text = None
    if all(c.get("model") == OPUS_55_USD_PER_M["model"] for c in calls):
        usd = (
            inp * OPUS_55_USD_PER_M["input"]
            + out * OPUS_55_USD_PER_M["output"]
            + crd * OPUS_55_USD_PER_M["cache_read"]
            + cwr * OPUS_55_USD_PER_M["cache_write"]
        ) / 1_000_000
        cost_text = f"about ${usd:.2f}"
    return {
        "input_tokens": inp,
        "cache_read_tokens": crd,
        "cache_write_tokens": cwr,
        "output_tokens": out,
        "cost_text": cost_text,
    }


def what_the_coach_saw(athlete_id: int, package_id: int) -> dict | None:
    """The package as sent, with the token counts (refused tries included) and totals (D3 7.2)."""
    found = _store.package(athlete_id, package_id)
    if found is not None:
        calls = _store.calls_for_package(athlete_id, package_id)
        found["calls"] = calls
        found["totals"] = _call_totals(calls)
    return found


def needs_you(athlete_id: int) -> list[dict]:
    """Home's "For you" lines that come from coaching; none of them spends tokens (D4 Home 1)."""
    out = []
    since = (_package.today(athlete_id) - timedelta(days=READY_DAYS - 1)).isoformat()
    for item in activities.list(athlete_id, start=since):
        t = thread(athlete_id, activity_id=item["id"])
        name = item.get("name") or item["sport"].capitalize()
        base = {"activity_id": item["id"], "name": name, "date": item["local_date"]}
        check = analysis.hr_check(athlete_id, item["id"])
        if check is not None and check.open:
            out.append({**base, "kind": "hr_check", "text": f"{name}: heart rate ran high, anything going on?"})
        elif t is None or not (t["has_note"] or t["questions"]):
            if _flow.processed(athlete_id, item):
                out.append({**base, "kind": "ready", "text": f"{name}: ready for coaching"})
    cutoff = athletes.profile_start(athlete_id)
    for row in _store.threads(athlete_id, ("activity", "general", "onboarding")):
        msgs = _store.messages(athlete_id, row["id"])
        if cutoff:
            msgs = [m for m in msgs if m["created_utc"] >= cutoff]
        last = next((m for m in reversed(msgs) if m["role"] == "coach"), None)
        if last is None or (row["seen_utc"] and row["seen_utc"] >= last["created_utc"]):
            continue
        item = activities.get(athlete_id, row["activity_id"]) if row["activity_id"] else None
        name = (item.get("name") or item["sport"].capitalize()) if item else "Coach chat"
        kind = {"question": "questions", "note": "note"}.get(last["kind"], "reply")
        words = {"questions": "the coach has questions", "note": "coach note ready", "reply": "the coach replied"}
        out.append({"kind": kind, "thread_id": row["id"], "activity_id": row["activity_id"], "name": name,
                    "text": f"{name}: {words[kind]}"})  # fmt: skip
    today = _package.today(athlete_id)
    since = ((athletes.profile(athlete_id) or {}).get("onboarded_utc") or "9999")[:10]
    for b in trends.breaks(athlete_id):  # JP 11 Dec: only breaks since sign-up, and only once they have ended
        if (b["found_by"] == "cyclotron" and not b["answered_utc"] and b["end_date"] >= since
                and b["end_date"] < today.isoformat()):  # fmt: skip
            s, e = date.fromisoformat(b["start_date"]), date.fromisoformat(b["end_date"])
            start_text = f"{s.day} {s:%b %Y}" if s.year != e.year else f"{s.day} {s:%b}"
            end_text = f"{e.day} {e:%b %Y}" if e.year != today.year else f"{e.day} {e:%b}"
            out.append(
                {"kind": "break", "break_id": b["id"], "text": f"What was the break from {start_text} to {end_text}?"}
            )
    return out
