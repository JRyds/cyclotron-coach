"""Ports v1 tests/test_profile.py to the versioned coach profile, and annex C.16.1 / E.22."""

import pytest

from cyclotron.athletes import _profile_models, api


def test_versions_are_never_overwritten():
    assert api.save_coach_profile(1, {"background": "- Sprinter"}, "onboarding") == 1
    assert api.save_coach_profile(1, {"background": "- Track sprinter"}, "chat") == 2
    current = api.coach_profile(1)
    assert current["version"] == 2 and current["sections"]["background"] == {"text": "- Track sprinter"}


def test_a_section_that_does_not_fit_its_model_is_refused():
    with pytest.raises(_profile_models.ProfileError):
        api.save_coach_profile(1, {"background": "x" * 6000}, "onboarding")
    assert api.coach_profile(1) is None


def test_data_sections_are_cleaned_and_merged():
    api.save_coach_profile(1, {"availability": {"days": ["tue", "Saturday", "sat"], "long_day": "sun"}}, "onboarding")
    api.save_coach_profile(
        1, {"goals": {"goals": [{"type": "metric", "measure": "ftp", "target": "250 W", "by": "2027-06-01"}]}}, "chat"
    )
    sections = api.coach_profile(1)["sections"]
    assert sections["availability"] == {"days": ["Tuesday", "Saturday"], "long_day": "Sunday"}
    assert sections["goals"]["goals"][0]["measure"] == "ftp"


def test_coach_settings_default_to_suggestions():
    """JP 10 Dec: the coach suggests, the athlete accepts each."""
    assert api.coach_settings(1) == {"input_level": "suggestions", "detail": "standard", "encouragement": "measured"}
    api.save_coach_profile(1, {"coach_settings": {"detail": "full"}}, "settings")
    assert api.coach_settings(1)["detail"] == "full" and api.coach_profile(1) is not None
    with pytest.raises(ValueError):
        api.set_coach_settings(1, {"detail": "endless"})


def test_unknown_sections_and_sources_are_refused():
    with pytest.raises(ValueError):
        api.save_coach_profile(1, {"diary": "x"}, "chat")
    with pytest.raises(ValueError):
        api.save_coach_profile(1, {"background": "x"}, "garmin")
