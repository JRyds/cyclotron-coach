"""Home and history extras (2.0.4): Hide/Show sections, the history date arrows, one-tap break answers, page
failures written to the event log with their module."""

from fastapi.testclient import TestClient

from cyclotron.coach import api as coach
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends
from cyclotron.web.tests.conftest import token


def test_home_sections_hide_and_show_and_history_steps_through_dates(signed_in):
    home = signed_in.get("/").text
    assert 'aria-controls="sec-morning"' in home and 'aria-controls="sec-figures"' in home and "home.js" in home
    page = signed_in.get("/history/ftp?range=6w").text
    assert 'aria-label="Previous 6 weeks"' in page and 'aria-label="Next 6 weeks"' not in page
    back = signed_in.get("/history/ftp?range=6w&end=2025-01-31").text
    assert 'aria-label="Next 6 weeks"' in back and "21 Dec 2024 – 31 Jan 2025" in back


def test_a_break_is_answered_with_one_tap(signed_in, monkeypatch):
    seen = []
    monkeypatch.setattr(coach, "needs_you", lambda a: [{"kind": "break", "break_id": 7, "text": "What was the break?"}])
    monkeypatch.setattr(trends, "answer_break", lambda a, b, kind: seen.append((b, kind)))
    home = signed_in.get("/")
    assert 'action="/breaks/7"' in home.text and ">Illness</button>" in home.text
    signed_in.post("/breaks/7", data={"kind": "illness", "csrf_token": token(home)})
    assert seen == [(7, "illness")]


def test_a_failing_page_is_logged_with_its_module(signed_in, monkeypatch):
    def broken(a):
        raise RuntimeError("boom")

    monkeypatch.setattr(coach, "needs_you", broken)
    raw = TestClient(signed_in.app, raise_server_exceptions=False, cookies=signed_in.cookies)
    assert raw.get("/").status_code == 500
    monkeypatch.setattr(coach, "needs_you", lambda a: [])
    events = [e for e in platform.recent(1) if e["kind"] == "page"]
    assert events and events[0]["module"] == "web" and "RuntimeError: boom" in events[0]["text"]
    assert '<th scope="col">Module</th>' in signed_in.get("/settings/log").text
