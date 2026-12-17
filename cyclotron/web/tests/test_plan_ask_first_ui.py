"""Tests for Part A & D3 UI: numbered question list inside coach bubble and paragraph display with blank lines."""

from cyclotron.coach import _store


def test_coach_chat_renders_questions_as_numbered_list_and_keeps_paragraphs(signed_in):
    tid = _store.new_thread(1, "plan")
    _store.add_message(1, tid, "athlete", "chat", "Plan my next two weeks")
    _store.add_message(
        1,
        tid,
        "coach",
        "chat",
        "Before I draw the plan, two quick questions.",
        {
            "figures": [],
            "choices": [],
            "questions": ["Which days do you lift this week?", "Any other activities planned?"],
        },
    )
    _store.add_message(1, tid, "athlete", "chat", "I lift Tuesday and walk daily.")
    _store.add_message(
        1,
        tid,
        "coach",
        "chat",
        "First paragraph explaining the week.\n\nSecond paragraph on recovery.\n\nThird paragraph on pacing.",
        {"figures": [], "choices": [], "questions": []},
    )

    resp = signed_in.get(f"/coach?thread={tid}")
    assert resp.status_code == 200
    assert '<ol class="bubble-questions">' in resp.text
    assert "<li>Which days do you lift this week?</li>" in resp.text
    assert "<li>Any other activities planned?</li>" in resp.text
    # No empty <ol> rendered on the second coach reply
    assert resp.text.count('<ol class="bubble-questions">') == 1
    # Blank lines preserved inside .bubble-text (which has white-space: pre-wrap in style.css)
    assert (
        '<div class="bubble-text">First paragraph explaining the week.\n\n'
        "Second paragraph on recovery.\n\nThird paragraph on pacing.</div>" in resp.text
    )
