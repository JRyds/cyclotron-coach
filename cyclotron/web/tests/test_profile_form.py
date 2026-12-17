"""Tests for Part G2: profile form 60-character error/hint on Other activities and Injuries Yes/No."""

from cyclotron.athletes import api as athletes
from cyclotron.web.tests.conftest import post


def test_profile_other_activity_60_char_hint_and_error(signed_in):
    page = signed_in.get("/settings/profile")
    assert page.status_code == 200
    assert 'maxlength="60"' in page.text
    assert "Up to 60 characters" in page.text

    too_long = "A" * 61
    resp = post(signed_in, "/settings/profile", {"other0": too_long}, "/settings/profile")
    assert resp.status_code == 200
    assert "up to 60 characters" in resp.text.lower()
    current = athletes.coach_profile(1)
    assert not current or not (current["sections"].get("other_activities") or {}).get("activities")

    exact = "B" * 60
    ok = post(signed_in, "/settings/profile", {"other0": exact}, "/settings/profile")
    assert ok.status_code == 200
    assert "Saved." in ok.text
    saved = athletes.coach_profile(1)["sections"]["other_activities"]["activities"]
    assert saved == [{"name": exact, "notes": ""}]


def test_profile_injuries_yes_no_question(signed_in):
    page = signed_in.get("/settings/profile")
    assert "Any injuries or niggles?" in page.text

    # No -> sets none: true and clears injuries
    post(
        signed_in,
        "/settings/profile",
        {"has_injuries": "no", "injury0": "Left knee", "injury0_status": "current"},
        "/settings/profile",
    )
    inj_no = athletes.coach_profile(1)["sections"]["injuries"]
    assert inj_no["none"] is True and inj_no["injuries"] == []

    # Yes -> saves injuries list and none: false, list shown on reload
    post(
        signed_in,
        "/settings/profile",
        {"has_injuries": "yes", "injury0": "Right knee", "injury0_status": "past", "injury0_notes": "Old tweak"},
        "/settings/profile",
    )
    inj_yes = athletes.coach_profile(1)["sections"]["injuries"]
    assert inj_yes["none"] is False
    assert inj_yes["injuries"] == [{"area": "Right knee", "status": "past", "notes": "Old tweak"}]
    reloaded = signed_in.get("/settings/profile")
    assert 'id="injury-list">' in reloaded.text  # visible (not hidden) when Yes is saved
