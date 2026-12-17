"""End-to-end tests for ask-first planning UI: numbered questions, blank-line paragraphs, and /saw refused + totals."""

from datetime import date

from cyclotron.coach import _package, _schema, _store, api as coach
from cyclotron.coach.tests.test_coach import fake  # noqa: F401 - pytest fixture
from cyclotron.web.tests.conftest import client, signed_in  # noqa: F401 - pytest fixtures

DAY = date(2026, 1, 5)


def test_coach_chat_renders_questions_paragraphs_and_saw_refused_totals(signed_in, fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    questions = ["Which days do you lift this week?", "Any other activities planned?"]
    fake.replies = [
        # Turn 1: questions reply (accepted on first try)
        _schema.Reply(text="Before I draw the plan, two quick questions.", figures=[], questions=questions),
        # Turn 2: first try refused by voice check, second try accepted with 3 paragraphs
        _schema.Reply(text="You decide how to ride.", figures=[]),
        _schema.Reply(
            text="First paragraph explaining the week.\n\nSecond paragraph on recovery.\n\nThird paragraph on pacing.",
            figures=[],
        ),
    ]

    tid = coach.new_plan_thread(1)
    coach.chat(1, "Plan my next two weeks", thread_id=tid)
    coach.chat(1, "I lift Tuesday and walk daily.", thread_id=tid)

    resp = signed_in.get(f"/coach?thread={tid}")
    assert resp.status_code == 200
    assert '<ol class="bubble-questions">' in resp.text
    assert "<li>Which days do you lift this week?</li>" in resp.text
    assert "<li>Any other activities planned?</li>" in resp.text
    assert resp.text.count('<ol class="bubble-questions">') == 1
    assert (
        '<div class="bubble-text">First paragraph explaining the week.\n\n'
        "Second paragraph on recovery.\n\nThird paragraph on pacing.</div>" in resp.text
    )

    # Check "What the coach saw" on turn 2's package: 2 tries, first Refused, total row shown
    msgs = _store.messages(1, tid)
    last_coach = [m for m in msgs if m["role"] == "coach"][-1]
    saw_resp = signed_in.get(f"/saw/{last_coach['package_id']}")
    assert saw_resp.status_code == 200
    assert saw_resp.text.count('<span class="tag-chip">Refused</span>') == 1
    assert "Total (about $0.00)" in saw_resp.text
