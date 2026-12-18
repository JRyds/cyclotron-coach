"""Tests for the 15 curated parametric cycling session archetypes (Slice 3)."""

import pytest

from cyclotron.calendar import api as calendar


def test_every_archetype_and_level_validates_with_erg_on_and_off():
    assert len(calendar.ARCHETYPES) == 15
    for key, meta in calendar.ARCHETYPES.items():
        for level in (1, 2, 3, 4):
            w_erg = calendar.build_archetype(key, level, erg_on=True)
            assert calendar.check_workout(w_erg, erg_on=True) == []
            if meta["erg_only"]:
                with pytest.raises(ValueError, match="requires ERG mode"):
                    calendar.build_archetype(key, level, erg_on=False)
            else:
                w_no_erg = calendar.build_archetype(key, level, erg_on=False)
                assert calendar.check_workout(w_no_erg, erg_on=False) == []


def test_archetype_menu_hides_erg_only_when_erg_off():
    erg_keys = {item["key"] for item in calendar.archetype_menu(erg_on=True)}
    no_erg_keys = {item["key"] for item in calendar.archetype_menu(erg_on=False)}
    assert "vo2_short_30_15" in erg_keys
    assert "vo2_short_30_15" not in no_erg_keys
    assert len(erg_keys) == 15
    assert len(no_erg_keys) == 14


def test_recovery_spin_30_min_is_single_step_and_custom_name_notes_kept():
    w = calendar.build_archetype(
        "recovery_spin", 1, minutes=30, erg_on=False, name="Easy Spin", notes="Keep cadence high."
    )
    assert len(w["items"]) == 1
    assert w["name"] == "Easy Spin"
    assert w["notes"] == "Keep cadence high."


def test_archetype_rejects_bad_inputs():
    with pytest.raises(ValueError, match="Unknown workout archetype"):
        calendar.build_archetype("does_not_exist", 1)
    with pytest.raises(ValueError, match="between 1 and 4"):
        calendar.build_archetype("sweet_spot", 5)
    with pytest.raises(ValueError, match="between 1 and 4"):
        calendar.build_archetype("sweet_spot", True)
    with pytest.raises(ValueError, match="between 15 and 360"):
        calendar.build_archetype("endurance", 1, minutes=5)
    with pytest.raises(ValueError, match="must be text"):
        calendar.build_archetype("endurance", 1, name=123)  # type: ignore[arg-type]
    # recovery_spin L4 stays Z1 (<= 55%), durability_late_tempo hits exact target minutes
    rec60 = calendar.build_archetype("recovery_spin", 4)
    assert all(s["target"]["high_pct"] <= 55 for s in rec60["items"])
    dur = calendar.build_archetype("durability_late_tempo", 1, minutes=90)
    assert calendar.planned_seconds(calendar.Workout.model_validate(dur)) == 90 * 60
