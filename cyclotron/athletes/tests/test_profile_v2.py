"""Tests for v2 structured coach profile, locked Step 5 goals, migration, size cap, and profile_start."""

import json
from datetime import date

import pytest

from cyclotron.athletes import _profile_models, api
from cyclotron.platform import api as platform


def _full_v2() -> dict:
    return {
        "week": {
            "days": {d: 120 for d in api.DAYS},
            "trainer": "smart_trainer",
            "trainer_other": "",
            "erg": True,
        },
        "other_sessions": {
            "sessions": [
                {"activity": "strength", "times": 2, "days": ["Tuesday", "Thursday"], "minutes": 45, "legs": "yes"},
                {"activity": "walking", "times": 3, "days": ["Monday", "Wednesday", "Friday"], "minutes": 30},
                {"activity": "hiking", "times": 1, "days": ["Sunday"], "minutes": 90, "legs": "a_little"},
                {"activity": "running", "times": 1, "days": ["Friday"], "minutes": 30, "legs": "yes"},
                {"activity": "swimming", "times": 1, "days": ["Saturday"], "minutes": 45},
                {"activity": "yoga", "times": 2, "days": ["Monday", "Thursday"], "minutes": 20},
            ]
        },
        "away": {
            "ranges": [
                {"from_date": f"2027-0{i}-01", "to_date": f"2027-0{i}-10", "kind": "holiday"} for i in range(1, 6)
            ]
        },
        "goals_v2": {
            "maintenance": False,
            "goals": [
                {
                    "kind": "event",
                    "event_name": "A" * 60,
                    "event_type": "gran_fondo",
                    "distance_km": 180,
                    "climbing_m": 3200,
                    "by": "2027-06-20",
                    "main": True,
                },
                {
                    "kind": "event",
                    "event_name": "B" * 60,
                    "event_type": "multi_day",
                    "days": 7,
                    "distance_km": 950,
                    "climbing_m": 14000,
                    "by": "2027-08-10",
                },
                {
                    "kind": "metric",
                    "measure": "watts_at_z2",
                    "target_value": 210,
                    "by": "2027-05-01",
                },
            ],
        },
        "injuries_v2": {
            "has_injury": True,
            "injuries": [
                {"area": area, "note": "n" * 100}
                for area in ("knee", "hip", "lower_back", "neck_shoulder", "hand_wrist")
            ],
        },
        "preferences": {"intensity_mix": "pyramidal", "notes": "x" * 500},
    }


def test_v2_profile_saves_and_stays_under_1200_token_cap():
    ver = api.save_coach_profile(1, _full_v2(), "onboarding", confirmed=True)
    assert ver == 1
    row = api.coach_profile(1)
    assert row["schema_version"] == 2
    compact = api.compact_coach_profile(1)
    assert set(compact) == {"week", "other", "away", "goals", "injuries", "mix", "notes"}
    rendered = json.dumps(compact, separators=(",", ":"))
    assert len(rendered) / 4 <= 1200
    assert api.settings_on(1, date(2026, 12, 17))["erg"] is True


def test_locked_step5_goals_and_caps():
    # Maintenance with no goals passes; maintenance with goals fails
    api.save_coach_profile(1, {"goals_v2": {"maintenance": True, "goals": []}}, "onboarding")
    with pytest.raises(_profile_models.ProfileError):
        api.save_coach_profile(
            1,
            {
                "goals_v2": {
                    "maintenance": True,
                    "goals": [
                        {"kind": "metric", "measure": "ftp", "target_value": 250, "by": "2027-06-01", "main": True}
                    ],
                }
            },
            "onboarding",
        )
    # Weight metric, time_trial event, multi_day missing days, distance > 10,000, two main goals all refused
    bad_cases = [
        {
            "goals_v2": {
                "goals": [{"kind": "metric", "measure": "weight", "target_value": 70, "by": "2027-06-01", "main": True}]
            }
        },
        {
            "goals_v2": {
                "goals": [
                    {"kind": "event", "event_name": "TT", "event_type": "time_trial", "by": "2027-06-01", "main": True}
                ]
            }
        },
        {
            "goals_v2": {
                "goals": [
                    {"kind": "event", "event_name": "Tour", "event_type": "multi_day", "by": "2027-06-01", "main": True}
                ]
            }
        },
        {
            "goals_v2": {
                "goals": [
                    {
                        "kind": "event",
                        "event_name": "Long",
                        "event_type": "brevet",
                        "distance_km": 10001,
                        "by": "2027-06-01",
                        "main": True,
                    }
                ]
            }
        },
        {
            "goals_v2": {
                "goals": [
                    {"kind": "metric", "measure": "ftp", "target_value": 250, "by": "2027-06-01", "main": True},
                    {"kind": "metric", "measure": "best_5min", "target_value": 320, "by": "2027-07-01", "main": True},
                ]
            }
        },
        {"preferences": {"intensity_mix": "pyramidal", "notes": "x" * 501}},
        {"away": {"ranges": [{"from_date": "2027-01-01", "to_date": "2027-04-01", "kind": "holiday"}]}},
    ]
    for bad in bad_cases:
        with pytest.raises(_profile_models.ProfileError):
            api.save_coach_profile(1, bad, "onboarding")
    # 10,000 km brevet is accepted
    api.save_coach_profile(
        1,
        {
            "goals_v2": {
                "goals": [
                    {
                        "kind": "event",
                        "event_name": "Transcon",
                        "event_type": "brevet",
                        "distance_km": 10000,
                        "by": "2027-07-01",
                        "main": True,
                    }
                ]
            }
        },
        "settings",
    )


def test_v1_to_v2_migration_is_idempotent_and_drops_unused_sections():
    api.save_coach_profile(
        1,
        {
            "background": "- 10 years riding",
            "current_training": {"company": "solo", "notes": "Usually 5h/wk"},
            "availability": {"days": ["Monday", "Saturday"], "long_day": "Saturday"},
            "indoor_setup": {"trainer": "Wahoo Kickr smart", "power_source": "Favero", "erg": True},
            "kit": {"bikes": [{"name": "Road bike", "power_meter": True}]},
            "biomechanics": "saddle 735mm",
            "other_activities": {"activities": [{"name": "Gym lifting", "notes": "legs"}]},
            "injuries": {"injuries": [{"area": "Right knee", "status": "current", "notes": "low cadence"}]},
            "training_preferences": {"style": "structured", "intensity_mix": "pyramidal", "notes": "Prefer mornings"},
            "goals": {
                "goals": [
                    {"type": "metric", "measure": "ftp", "target": "260 W", "target_value": 260, "by": "2027-06-01"},
                    {"type": "metric", "measure": "weight", "target": "70 kg", "target_value": 70, "by": "2027-06-01"},
                ]
            },
            "notes": "Keep Sundays flexible",
        },
        "onboarding",
    )
    v2_ver = api.migrate_coach_profile(1)
    assert v2_ver == 2
    assert api.migrate_coach_profile(1) is None  # idempotent
    row = api.coach_profile(1)
    assert row["schema_version"] == 2 and row["source"] == "migration"
    compact = api.compact_coach_profile(1)
    assert not (set(compact) & {"background", "current_training", "kit", "biomechanics"})
    assert compact["week"]["trainer"] == "smart_trainer" and compact["week"]["erg"] is True
    assert len(compact["goals"]) == 1 and compact["goals"][0]["m"] == "ftp"
    assert "Keep Sundays flexible" in compact["notes"] and "Usually 5h/wk" in compact["notes"]
    # Old v1 row is still preserved in history
    with platform.connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM athletes_coach_profiles WHERE athlete_id = 1").fetchone()[0]
    assert count == 2


def test_profile_start_moves_only_on_real_onboarding_or_settings_save(monkeypatch):
    times = iter(["2026-12-10T10:00:00Z", "2026-12-11T10:00:00Z", "2026-12-12T10:00:00Z", "2026-12-13T10:00:00Z"])
    monkeypatch.setattr(platform, "utc_now", lambda: next(times))
    api.save_coach_profile(1, {"preferences": {"intensity_mix": "pyramidal", "notes": "v1"}}, "onboarding")
    assert api.profile_start(1) == "2026-12-10T10:00:00Z"
    # No-op settings save with identical answers does not move profile_start
    api.save_coach_profile(1, {"preferences": {"intensity_mix": "pyramidal", "notes": "v1"}}, "settings")
    assert api.profile_start(1) == "2026-12-10T10:00:00Z"
    # Coach-card profile update does not move profile_start
    api.save_coach_profile(1, {"preferences": {"intensity_mix": "polarised", "notes": "v1"}}, "coach")
    assert api.profile_start(1) == "2026-12-10T10:00:00Z"
    # Real settings change moves profile_start
    api.save_coach_profile(1, {"preferences": {"intensity_mix": "polarised", "notes": "v2"}}, "settings")
    assert api.profile_start(1) == "2026-12-12T10:00:00Z"
