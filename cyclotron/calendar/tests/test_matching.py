"""Tests for automatic matching, manual matching, unmatching, and intent copy rules (decisions 2 & 3)."""

from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.platform import api as platform
from tests import fit_samples


def _add_fit(garmin_id: str, data: bytes, summary: dict) -> int:
    rel = f"fit/1/{garmin_id}.fit"
    path = platform.data_path() / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return activities.add_from_fit(1, garmin_id, rel, summary)


def _plan_workout(athlete_id: int, name: str, day: date, today: date, intent: str | None = "hard") -> int:
    wid = calendar.save_workout(
        athlete_id,
        None,
        calendar.Workout(
            name=name,
            intent=intent,
            items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
        ),
        today,
    )
    return calendar.schedule(athlete_id, wid, day, today)


def test_auto_match_rules_and_intent_copy():
    r1 = _add_fit("r1", fit_samples.workout_ride(), {"activityName": "Morning Ramp"})
    r2 = _add_fit("r2", fit_samples.workout_ride(), {"activityName": "Second Ramp"})
    _add_fit("run1", fit_samples.run(), {"activityName": "Evening Run"})
    _add_fit("other", fit_samples.ride(), {"activityName": "Free Ride"})

    ride_day = date.fromisoformat(activities.get(1, r1)["local_date"])
    today = ride_day
    athletes.save_profile(1, time_zone="Europe/Madrid")
    s1 = _plan_workout(1, "Made-up ramp", ride_day, today, intent="hard")
    s2 = _plan_workout(1, "Made-up ramp", ride_day, today, intent="steady")
    activities.set_input(1, r2, label="easy")  # athlete already set an intent -> must be preserved

    assert calendar.match(1) == 2
    assert calendar.session(1, s1, today).activity_id == r1
    assert calendar.session(1, s2, today).activity_id == r2
    assert activities.get_input(1, r1)["label"] == "hard"
    assert activities.get_input(1, r2)["label"] == "easy"

    # Matched session cannot move (annex E.25)
    with pytest.raises(ValueError, match="matched"):
        calendar.move(1, s1, date.fromordinal(ride_day.toordinal() + 1), today)


def test_decision_2_no_intent_copy_when_ride_is_noted():
    r1 = _add_fit("r1", fit_samples.ride(), {"activityName": "Tempo Ride"})
    ride_day = date.fromisoformat(activities.get(1, r1)["local_date"])
    today = date.fromordinal(ride_day.toordinal() + 1)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    s1 = _plan_workout(1, "Tempo", ride_day, today, intent="steady")

    calendar.match_by_hand(1, s1, r1, noted=frozenset({r1}))
    assert calendar.session(1, s1, today).activity_id == r1
    assert activities.get_input(1, r1)["label"] is None


def test_manual_match_today_and_past_plus_decision_3_unmatch():
    r_today = _add_fit("rt", fit_samples.ride(), {"activityName": "Today Ride"})
    ride_day = date.fromisoformat(activities.get(1, r_today)["local_date"])
    next_day = date.fromordinal(ride_day.toordinal() + 1)
    athletes.save_profile(1, time_zone="Europe/Madrid")

    s_today = _plan_workout(1, "Sweet Spot", ride_day, ride_day, intent="hard")
    s_other = _plan_workout(1, "Wrong Day", next_day, ride_day, intent="easy")

    # Wrong day refused
    with pytest.raises(ValueError):
        calendar.match_by_hand(1, s_other, r_today)

    assert [r["id"] for r in calendar.rides_to_match(1, ride_day)] == [r_today]
    calendar.match_by_hand(1, s_today, r_today)
    assert calendar.rides_to_match(1, ride_day) == []
    assert activities.get_input(1, r_today)["label"] == "hard"

    # Unmatch on a past day -> session returns to Missed, ride's intent stays (decision 3)
    assert calendar.unmatch(1, s_today) is True
    assert calendar.session(1, s_today, next_day).activity_id is None
    assert calendar.session(1, s_today, next_day).missed is True
    assert activities.get_input(1, r_today)["label"] == "hard"
    assert calendar.unmatch(1, s_today) is False


def test_unmatch_sticks_across_auto_match_and_move():
    r1 = _add_fit("r1", fit_samples.workout_ride(), {"activityName": "Ramp Ride"})
    ride_day = date.fromisoformat(activities.get(1, r1)["local_date"])
    next_day = date.fromordinal(ride_day.toordinal() + 1)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    s1 = _plan_workout(1, "Made-up ramp", ride_day, ride_day, intent="hard")

    assert calendar.match(1) == 1
    assert calendar.unmatch(1, s1) is True
    # Auto-match must not re-match the unmatched ride
    assert calendar.match(1) == 0
    assert calendar.session(1, s1, ride_day).activity_id is None

    # Moving the session to another day and back creates a new session row; ride still stays unmatched
    s_moved = calendar.move(1, s1, next_day, ride_day)
    s_back = calendar.move(1, s_moved, ride_day, ride_day)
    assert s_back != s1
    assert calendar.match(1) == 0
    assert calendar.session(1, s_back, ride_day).activity_id is None


def test_unmatch_cleared_by_hand_match_and_other_ride_still_matches():
    r1 = _add_fit("r1", fit_samples.workout_ride(), {"activityName": "First Ramp"})
    r2 = _add_fit("r2", fit_samples.workout_ride(), {"activityName": "Second Ramp"})
    ride_day = date.fromisoformat(activities.get(1, r1)["local_date"])
    athletes.save_profile(1, time_zone="Europe/Madrid")
    s1 = _plan_workout(1, "Made-up ramp", ride_day, ride_day, intent="hard")

    assert calendar.match(1) == 1
    assert calendar.session(1, s1, ride_day).activity_id == r1
    assert calendar.unmatch(1, s1) is True

    # Hand match still works for r1 and clears the unmatch memory; a second Unmatch is remembered again
    calendar.match_by_hand(1, s1, r1)
    assert calendar.session(1, s1, ride_day).activity_id == r1
    assert calendar.unmatch(1, s1) is True

    # Another unmatched ride with the same workout name on the same day still matches normally
    assert calendar.match(1) == 1
    assert calendar.session(1, s1, ride_day).activity_id == r2
    # And if s2 is added for the same day, r1 is still skipped by auto-match
    s2 = _plan_workout(1, "Made-up ramp", ride_day, ride_day, intent="steady")
    assert calendar.match(1) == 0
    assert calendar.session(1, s2, ride_day).activity_id is None


def test_match_only_limits_candidates_and_handles_non_candidates():
    r_old = _add_fit("old", fit_samples.workout_ride(), {"activityName": "Old Ramp"})
    r_new = _add_fit("new", fit_samples.workout_ride(), {"activityName": "New Ramp"})
    r_free = _add_fit("free", fit_samples.ride(), {"activityName": "Free Ride"})
    ride_day = date.fromisoformat(activities.get(1, r_old)["local_date"])
    athletes.save_profile(1, time_zone="Europe/Madrid")
    s1 = _plan_workout(1, "Made-up ramp", ride_day, ride_day, intent="hard")
    s2 = _plan_workout(1, "Made-up ramp", ride_day, ride_day, intent="steady")

    # Non-candidate id (free ride or unknown id) matches nothing and does not fail
    assert calendar.match(1, only=frozenset({r_free, 99999})) == 0
    assert calendar.match(1, only=frozenset()) == 0

    # Restricting to r_new matches only r_new and leaves r_old unmatched; noted skips intent copy
    assert calendar.match(1, noted=frozenset({r_new}), only=frozenset({r_new})) == 1
    assert calendar.session(1, s1, ride_day).activity_id == r_new
    assert calendar.session(1, s2, ride_day).activity_id is None
    assert activities.get_input(1, r_new)["label"] is None
    assert activities.get_input(1, r_old)["label"] is None
