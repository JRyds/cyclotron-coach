"""Tests for Slice 1b: 8-step Onboarding wizard, Settings > What the coach knows, Start again, old-chat banner."""

from datetime import date, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.trends import api as trends
from cyclotron.web.tests.conftest import post
from cyclotron.web.tests.test_pages import ride


def _future(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def test_step1_requires_ftp_and_max_hr_methods(client):
    post(
        client, "/signup", {"username": "jp", "password": "a long password 1", "again": "a long password 1"}, "/signup"
    )
    base = {"name": "JP", "time_zone": "Europe/Berlin", "sex": "male", "birth_date": "1980-05-01",
            "weight": "74", "ftp": "250", "max_hr": "185", "garmin_key": "k"}  # fmt: skip
    bad = post(client, "/setup", base, "/setup")
    assert "Choose how you know your FTP" in bad.text
    assert "Choose how you know your max heart rate" in bad.text
    assert athletes.profile(1) is None

    ok = post(client, "/setup", {**base, "ftp_method": "test_20m", "max_hr_method": "max_test"}, "/setup")
    assert "Step 2 of 8" in ok.text


def test_onboarding_draft_stays_unsaved_until_step8_and_saves_all(signed_in):
    # Step 2: missing riding day refused
    bad2 = post(signed_in, "/setup/step/2", {}, "/setup/step/2")
    assert "at least one day" in bad2.text
    post(signed_in, "/setup/step/2", {"day_Tuesday": "1", "min_Tuesday": "60", "day_Saturday": "1",
                                      "min_Saturday": "180", "trainer": "smart_trainer", "erg": "yes"}, "/setup/step/2")  # fmt: skip
    # Step 3: duplicate kind refused, legs required for strength
    bad3 = post(signed_in, "/setup/step/3", {"other0_activity": "strength", "other0_times": "2", "other0_minutes": "45"},
                "/setup/step/3")  # fmt: skip
    assert "tires your legs" in bad3.text
    post(signed_in, "/setup/step/3", {"other0_activity": "strength", "other0_times": "2", "other0_minutes": "45",
                                      "other0_legs": "yes", "other0_day_Monday": "1"}, "/setup/step/3")  # fmt: skip
    # Step 4: away > 60 days refused
    bad4 = post(signed_in, "/setup/step/4", {"away0_from": _future(5), "away0_to": _future(80), "away0_kind": "holiday"},
                "/setup/step/4")  # fmt: skip
    assert "at most 60 days" in bad4.text
    post(signed_in, "/setup/step/4", {"away0_from": _future(10), "away0_to": _future(15), "away0_kind": "holiday"},
         "/setup/step/4")  # fmt: skip
    # Leaving at step 4 sends nothing to the DB yet
    assert athletes.coach_profile(1) is None

    # Step 5: Multi-day without days refused; valid Gran fondo passes
    bad5 = post(signed_in, "/setup/step/5", {"goal0_kind": "event", "goal0_event_name": "Alps Tour",
                                             "goal0_event_type": "multi_day", "goal0_by": _future(90),
                                             "goal_main": "0"}, "/setup/step/5")  # fmt: skip
    assert "between 2 and 30" in bad5.text
    post(signed_in, "/setup/step/5", {"goal0_kind": "event", "goal0_event_name": "Mallorca 312",
                                      "goal0_event_type": "gran_fondo", "goal0_distance_km": "167",
                                      "goal0_climbing_m": "2500", "goal0_by": _future(120), "goal_main": "0"},
         "/setup/step/5")  # fmt: skip
    # Step 6: Yes/No required
    bad6 = post(signed_in, "/setup/step/6", {}, "/setup/step/6")
    assert "Answer whether any current injury" in bad6.text
    post(signed_in, "/setup/step/6", {"has_injury": "yes", "inj0_area": "knee", "inj0_note": "Avoid heavy standing"},
         "/setup/step/6")  # fmt: skip
    # Step 7: notes > 500 chars refused
    bad7 = post(signed_in, "/setup/step/7", {"input_level": "suggestions", "detail": "standard",
                                             "encouragement": "measured", "intensity_mix": "pyramidal",
                                             "notes": "x" * 501}, "/setup/step/7")  # fmt: skip
    assert "500 characters or fewer" in bad7.text
    review = post(signed_in, "/setup/step/7", {"input_level": "suggestions", "detail": "standard",
                                               "encouragement": "measured", "intensity_mix": "pyramidal",
                                               "notes": "Prefer morning rides."}, "/setup/step/7")  # fmt: skip
    assert "Check and save" in review.text and "Mallorca 312" in review.text and "Change" in review.text
    assert athletes.coach_profile(1) is None  # still draft before Save

    done = post(signed_in, "/setup/step/8", {}, "/setup/step/8")
    assert "Saved. The coach reads this" in done.text
    saved = athletes.coach_profile(1)
    assert saved is not None and saved["schema_version"] == 2
    assert saved["sections"]["goals_v2"]["goals"][0]["event_name"] == "Mallorca 312"
    assert len(trends.breaks(1)) == 1


def test_settings_profile_migrates_v1_and_supports_noop_save(signed_in):
    # Seed a v1 profile with notes > 500 chars
    athletes.save_coach_profile(
        1,
        {
            "availability": {"days": ["Monday", "Saturday"], "long_day": "Saturday"},
            "notes": "a" * 550,
            "training_preferences": {"intensity_mix": "pyramidal"},
        },
        "onboarding",
        confirmed=True,
    )
    page = signed_in.get("/settings/profile").text
    assert "What the coach knows" in page
    assert "shorten them to 500 characters or fewer" in page
    assert "Pick how much time you have on each day" in page
    assert athletes.coach_profile(1)["schema_version"] == 2

    # Save week section with valid minutes -> moves profile_start; repeat identical save -> no-op
    p1 = post(signed_in, "/settings/profile/2", {"day_Monday": "1", "min_Monday": "60", "day_Saturday": "1",
                                                 "min_Saturday": "180"}, "/settings/profile")  # fmt: skip
    assert "Saved Your week" in p1.text
    v1 = athletes.coach_profile(1)["version"]
    p2 = post(signed_in, "/settings/profile/2", {"day_Monday": "1", "min_Monday": "60", "day_Saturday": "1",
                                                 "min_Saturday": "180"}, "/settings/profile")  # fmt: skip
    assert "No changes in Your week" in p2.text
    assert athletes.coach_profile(1)["version"] == v1


def test_start_again_requires_start_and_clears_to_step2(signed_in):
    post(signed_in, "/settings/profile/2", {"day_Monday": "1", "min_Monday": "60"}, "/settings/profile")
    assert athletes.coach_profile(1) is not None

    page = signed_in.get("/settings/start-again").text
    assert "Start again?" in page and "Type START to confirm" in page

    wrong = post(signed_in, "/settings/start-again", {"confirm": "start"}, "/settings/start-again")
    assert "Type START in capitals" in wrong.text
    assert athletes.coach_profile(1) is not None

    ok = post(signed_in, "/settings/start-again", {"confirm": "START"}, "/settings/start-again")
    assert "Step 2 of 8" in ok.text
    assert athletes.coach_profile(1) is None
    assert athletes.profile(1)["name"] == "JP"  # Step 1 untouched


def test_old_chat_and_ride_note_show_cutoff_banner(signed_in, monkeypatch):
    aid = ride()
    old_chat = {
        "id": 10,
        "kind": "general",
        "messages": [
            {
                "id": 1,
                "role": "athlete",
                "kind": "chat",
                "text": "Old question",
                "paired": False,
                "open": False,
                "answer": None,
                "body": None,
                "actions": [],
                "package_id": None,
            },
            {
                "id": 2,
                "role": "coach",
                "kind": "reply",
                "text": "Old coach answer",
                "paired": False,
                "open": False,
                "answer": None,
                "body": None,
                "actions": [],
                "package_id": None,
            },
        ],
        "questions": [],
        "has_note": False,
        "note_stale": False,
        "note_due": False,
        "before_profile_start": True,
        "profile_start_utc": "2026-12-17T10:00:00Z",
    }
    old_ride = {
        "id": 11,
        "kind": "activity",
        "messages": [
            {
                "id": 3,
                "role": "coach",
                "kind": "note",
                "text": "Old note",
                "paired": False,
                "open": False,
                "answer": None,
                "superseded": False,
                "stale": False,
                "body": {"headline": "Steady ride", "opening": "Nice Z2.", "summary": "", "sections": []},
                "actions": [],
                "package_id": None,
            },
        ],
        "questions": [],
        "has_note": True,
        "note_stale": False,
        "note_due": False,
        "before_profile_start": True,
        "profile_start_utc": "2026-12-17T10:00:00Z",
    }
    monkeypatch.setattr(coach, "seen", lambda athlete_id, thread_id: None)
    monkeypatch.setattr(
        coach,
        "thread",
        lambda athlete_id, activity_id=None, thread_id=None: old_ride if activity_id == aid else old_chat,
    )

    chat_html = signed_in.get("/coach?thread=10").text
    assert "Written before your profile changed on" in chat_html
    assert (
        "The coach doesn&#39;t see this conversation any more." in chat_html
        or "The coach doesn't see this conversation any more." in chat_html
    )
    assert "Start a new conversation" in chat_html
    assert 'name="text"' not in chat_html  # reply box replaced

    ride_html = signed_in.get(f"/activities/{aid}").text
    assert "Written before your profile changed on" in ride_html
    assert "Get coaching again" in ride_html
    assert 'id="reply"' not in ride_html  # reply box replaced


def test_settings_away_preserves_past_and_allows_ongoing_range(signed_in):
    past_from = (date.today() - timedelta(days=20)).isoformat()
    past_to = (date.today() - timedelta(days=10)).isoformat()
    ongoing_from = (date.today() - timedelta(days=2)).isoformat()
    ongoing_to = (date.today() + timedelta(days=3)).isoformat()
    athletes.save_coach_profile(
        1,
        {
            "away": {
                "ranges": [
                    {"from_date": past_from, "to_date": past_to, "kind": "holiday"},
                    {"from_date": ongoing_from, "to_date": ongoing_to, "kind": "busy"},
                ]
            }
        },
        "onboarding",
        confirmed=True,
    )
    page = signed_in.get("/settings/profile").text
    assert past_from not in page  # past range hidden on screen
    assert ongoing_from in page  # ongoing range visible

    # Saving unchanged ongoing range is a no-op and preserves the hidden past range
    v1 = athletes.coach_profile(1)["version"]
    noop = post(signed_in, "/settings/profile/4",
                {"away0_from": ongoing_from, "away0_to": ongoing_to, "away0_kind": "busy"},
                "/settings/profile")  # fmt: skip
    assert "No changes in Days away" in noop.text
    assert athletes.coach_profile(1)["version"] == v1
    assert len(athletes.coach_profile(1)["sections"]["away"]["ranges"]) == 2
