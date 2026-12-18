"""Tests for plan workout wording in house.md and plain item-tag plan validation messages (v2.3.2)."""

import json
import re
from pathlib import Path

import pytest

from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _package, _plan_checks, _plan_part, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures
from cyclotron.coach.tests.test_plan_slice3 import MONDAY, _good_plan_dict

HOUSE_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "planning_core.md"
EXPECTED_ITEM_HINT = (
    'workouts.w1.items.0: every workout item needs "item": "step" or "item": "repeat". '
    "A step also needs type, duration_kind, a duration and a target; a repeat needs count and steps."
)


def _extract_house_workout_example() -> dict:
    text = HOUSE_PATH.read_text(encoding="utf-8")
    match = re.search(r"```json\s*\n(.*?)\n\s*```", text, re.DOTALL)
    assert match is not None, "Expected a fenced ```json worked workout example in house.md"
    return json.loads(match.group(1))


def _plan_action(plan_dict: dict) -> _schema.Action:
    return _schema.Action(kind="plan", summary="Next week", reason="Ride backed.", content=json.dumps(plan_dict))


def test_house_workout_example_parses_and_validates_for_erg_on_and_off():
    workout = _extract_house_workout_example()
    assert calendar.check_workout(workout, erg_on=True) == []
    assert calendar.check_workout(workout, erg_on=False) == []


def test_house_workout_example_works_in_full_plan_reply(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    example = _extract_house_workout_example()
    plan_dict = _good_plan_dict(ride)
    plan_dict["workouts"] = {"w1": example}
    plan_dict["weeks"] = [plan_dict["weeks"][1]]
    plan_dict["changes"] = [{"kind": "add", "date": "2026-01-14", "workout": "w1"}]

    fake.replies = [
        _schema.Reply(
            text="Here is next week's session.", figures=["plan.rides.0.load.tss"], action=_plan_action(plan_dict)
        ),
    ]
    api.chat(1, "plan next week", kind="plan")

    card = api.open_plan(1)
    assert card is not None
    assert card["kind"] == "plan"
    assert card["proposal"]["content"]["plan"]["workouts"]["w1"]["name"] == example["name"]


def test_missing_item_tag_refused_with_plain_message_in_retry_and_coach_error(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad_plan = _good_plan_dict(ride)
    bad_plan["workouts"] = {
        "w1": {
            "name": "Missing Tag",
            "items": [
                {
                    "type": "active",
                    "duration_kind": "time",
                    "duration_s": 600,
                    "target": {"kind": "power_pct_ftp", "low_pct": 85, "high_pct": 90},
                }
            ],
        }
    }
    bad_reply = _schema.Reply(text="Proposed plan.", figures=["plan.rides.0.load.tss"], action=_plan_action(bad_plan))
    fake.replies = [bad_reply, bad_reply]

    with pytest.raises(api.CoachError) as exc_info:
        api.chat(1, "plan next week", kind="plan")

    assert api.open_plan(1) is None
    assert _store.actions(1) == []
    assert len(fake.sent) == 2
    retry_text = fake.sent[1]["messages"][-1]["content"][-1]["text"]
    assert EXPECTED_ITEM_HINT in retry_text
    assert EXPECTED_ITEM_HINT in str(exc_info.value)


def test_invalid_item_tag_gets_plain_message_and_other_errors_unchanged(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}
    known = _checks.paths(package)

    # Unknown item tag -> plain sentence
    invalid_tag = _good_plan_dict(ride)
    invalid_tag["workouts"]["w1"]["items"] = [
        {"item": "block", "type": "active", "duration_kind": "time", "duration_s": 600}
    ]
    _, probs_tag = _plan_checks.check_plan(1, invalid_tag, package, known, MONDAY)
    assert probs_tag == [EXPECTED_ITEM_HINT]

    # Non-tag validation error -> original Pydantic message preserved
    bad_intent = _good_plan_dict(ride)
    bad_intent["workouts"]["w1"]["intent"] = "turbo_blast"
    _, probs_intent = _plan_checks.check_plan(1, bad_intent, package, known, MONDAY)
    assert probs_intent == ["workouts.w1: Choose a valid workout intent or test."]
