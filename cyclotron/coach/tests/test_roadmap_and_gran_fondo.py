"""Tests for Slice 4: Training Block Roadmap (coach_roadmaps), gran_fondo discipline module, and lifecycle."""

import json
from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks, _knowledge, _package, _plan_part, _roadmap, _schema, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures
from cyclotron.platform import api as platform


def _sample_roadmap() -> dict:
    return {
        "goal_label": "Mallorca 312",
        "goal_date": "2026-04-25",
        "discipline": "gran_fondo",
        "weeks": [
            {
                "week_start": "2026-01-12",
                "phase": "build",
                "block_label": "Build 1",
                "week_in_block": 1,
                "block_weeks": 4,
                "focus": "Aerobic durability and Sweet Spot progression",
                "load_direction": "build",
                "key_archetypes": ["sweet_spot:L1", "endurance_long:L1"],
            },
            {
                "week_start": "2026-01-19",
                "phase": "build",
                "block_label": "Build 1",
                "week_in_block": 2,
                "block_weeks": 4,
                "focus": "Step up Sweet Spot duration and long ride time",
                "load_direction": "build",
                "key_archetypes": ["sweet_spot:L2", "endurance_long:L2"],
            },
            {
                "week_start": "2026-04-13",
                "phase": "taper",
                "block_label": "Taper",
                "week_in_block": 1,
                "block_weeks": 2,
                "focus": "Cut volume 41-60% while keeping short openers",
                "load_direction": "taper",
                "key_archetypes": ["taper_openers:L2"],
            },
        ],
    }


def test_roadmap_validation_rejects_non_monday_and_unknown_archetype():
    bad = _sample_roadmap()
    bad["weeks"][0]["week_start"] = "2026-01-13"  # Tuesday
    norm, probs = _roadmap.check(bad)
    assert norm is None and any("Monday" in p for p in probs)

    bad2 = _sample_roadmap()
    bad2["weeks"][0]["key_archetypes"] = ["not_a_real_session:L1"]
    norm2, probs2 = _roadmap.check(bad2)
    assert norm2 is None and any("unknown archetype" in p for p in probs2)

    bad3 = _sample_roadmap()
    bad3["weeks"][0]["week_in_block"] = 5
    norm3, probs3 = _roadmap.check(bad3)
    assert norm3 is None and any("week_in_block" in p for p in probs3)


def test_roadmap_card_accepts_appears_in_plan_part_and_supersedes_on_goal_change(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    card = _schema.Action(
        kind="roadmap",
        summary="14-week roadmap to Mallorca 312",
        reason="Structure Base, Build, Specificity and a 2-week Taper.",
        content=json.dumps(_sample_roadmap()),
    )
    assert _checks.action(card) == []

    fake.replies = [_schema.Reply(text="Here is your roadmap.", figures=[], action=card)]
    tid = api.chat(1, "Build my season roadmap for Mallorca 312", kind="plan")
    t = api.thread(1, thread_id=tid)
    action_id = t["messages"][-1]["actions"][0]["id"]
    assert api.active_roadmap(1) is None  # not active until accepted

    monkeypatch.setattr(platform, "utc_now", lambda: "2026-01-12T10:00:00Z")
    assert api.decide(1, action_id, True) is True
    active = api.active_roadmap(1)
    assert active is not None and active["goal_label"] == "Mallorca 312"

    summary = _plan_part.plan_part(1, date(2026, 1, 12))["roadmap"]
    assert summary is not None
    assert summary["this_week"]["block_label"] == "Build 1"
    assert summary["this_week"]["week_in_block"] == 1
    assert summary["next_week"]["week_in_block"] == 2
    assert summary["weeks_to_goal"] > 10

    # Changing Main Goal in Settings moves profile_start -> supersedes active roadmap
    monkeypatch.setattr(platform, "utc_now", lambda: "2026-01-12T10:05:00Z")
    athletes.save_coach_profile(
        1,
        {"goals_v2": {"maintenance": True, "goals": []}},
        "settings",
        confirmed=True,
    )
    assert api.active_roadmap(1) is None


def test_start_again_clears_roadmaps(fake):  # noqa: F811
    _roadmap.save(1, _sample_roadmap())
    assert api.active_roadmap(1) is not None
    res = api.start_again(1, date(2026, 1, 15))
    assert res["roadmaps"] == 1
    assert api.active_roadmap(1) is None


def test_gran_fondo_module_loads_only_for_gran_fondo_main_goal():
    gf_profile = {
        "goals_v2": {
            "maintenance": False,
            "goals": [
                {
                    "kind": "event",
                    "event_type": "gran_fondo",
                    "event_name": "Mallorca 312",
                    "by": "2026-04-25",
                    "main": True,
                }
            ],
        }
    }
    race_profile = {
        "goals_v2": {
            "maintenance": False,
            "goals": [{"kind": "event", "event_type": "race", "event_name": "Crit", "by": "2026-04-25", "main": True}],
        }
    }
    metric_profile = {
        "goals_v2": {
            "maintenance": False,
            "goals": [{"kind": "metric", "measure": "ftp", "target_value": 280, "by": "2026-04-25", "main": True}],
        }
    }
    maint_profile = {"goals_v2": {"maintenance": True, "goals": []}}

    assert "gran_fondo" in _knowledge.select("plan", profile=gf_profile)
    assert "gran_fondo" in _knowledge.select("note", profile=gf_profile)
    assert "gran_fondo" not in _knowledge.select("flag", profile=gf_profile)
    assert "gran_fondo" not in _knowledge.select("plan", profile=race_profile)
    assert "gran_fondo" not in _knowledge.select("plan", profile=metric_profile)
    assert "gran_fondo" not in _knowledge.select("plan", profile=maint_profile)
