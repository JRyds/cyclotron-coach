"""Tests for Slice 1a coach backend: compact profile package, old-notes cutoff, and Start again."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _package, _store, api as coach
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends
from tests import fit_samples


def _setup_athlete(aid: int, name: str) -> None:
    athletes.save_profile(aid, name=name, time_zone="Europe/Berlin", sex="male", birth_date="1985-01-01")
    athletes.add_value(aid, "ftp", 250.0, "onboarding", date(2026, 12, 1), method="test")
    athletes.add_value(aid, "max_hr", 185.0, "onboarding", date(2026, 12, 1), method="test")
    athletes.add_value(aid, "weight", 75.0, "onboarding", date(2026, 12, 1), method="scale")


def _workout(name: str) -> dict:
    return {
        "name": name,
        "intent": "easy",
        "items": [{"item": "step", "type": "active", "duration_kind": "time", "duration_s": 1800}],
    }


def _add_ride(aid: int, gid: str, day_iso: str) -> int:
    rel = f"fit/{aid}/{gid}.fit"
    path = platform.data_path() / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride_on(date.fromisoformat(day_iso)))
    return activities.add_from_fit(aid, gid, rel, {"activityName": f"Ride {day_iso}"})


def test_old_notes_cutoff_excludes_pre_start_notes_and_supersedes_old_cards(monkeypatch):
    _setup_athlete(1, "JP")
    act1 = _add_ride(1, "g-old", "2026-12-08")
    act2 = _add_ride(1, "g-new", "2026-12-12")
    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-09T10:00:00Z")
    tid1 = _store.thread_for(1, "activity", act1)
    mid1 = _store.add_message(1, tid1, "coach", "note", "old", body={"headline": "Old note", "sections": []})
    aid_old = _store.add_action(1, mid1, "coach_profile", {"summary": "Old card"})

    # Save profile at 2026-12-10 -> sets profile_start cutoff
    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-10T10:00:00Z")
    athletes.save_coach_profile(1, {"preferences": {"intensity_mix": "pyramidal", "notes": "Fresh start"}}, "settings")

    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-12T10:00:00Z")
    tid2 = _store.thread_for(1, "activity", act2)
    _store.add_message(1, tid2, "coach", "note", "new", body={"headline": "New note", "sections": []})

    # Direct decide() on pre-cutoff card before viewing thread must refuse and mark superseded
    assert coach.decide(1, aid_old, accept=True) is False
    notes, _ = _package._notes(1, None)
    assert [n["headline"] for n in notes] == ["New note"]

    old_thread = coach.thread(1, activity_id=act1)
    assert old_thread["before_profile_start"] is True
    assert old_thread["messages"][0]["actions"][0]["status"] == "superseded"
    assert any(a["id"] == aid_old and a["status"] == "superseded" for a in _store.actions(1))

    new_thread = coach.thread(1, activity_id=act2)
    assert new_thread["before_profile_start"] is False


def test_start_again_clears_coaching_and_keeps_rides_values_own_sessions_and_other_athlete():
    today = date(2026, 12, 17)
    _setup_athlete(1, "JP")
    _setup_athlete(2, "Sofia")
    for aid in (1, 2):
        athletes.save_coach_profile(
            aid,
            {"week": {"days": {"Monday": 60, "Saturday": 180}, "trainer": "smart_trainer", "erg": True}},
            "onboarding",
        )
        _add_ride(aid, f"ride-{aid}", "2026-12-15")
        tid = _store.new_thread(aid, "general")
        pkg_id = _store.save_package(aid, {"k": aid}, f"rendered-{aid}")
        with platform.connect() as conn:
            conn.execute(
                "INSERT INTO coach_calls (athlete_id, kind, model, effort, input_tokens, output_tokens, "
                "started_utc, package_id) VALUES (?, 'chat', 'claude-opus-5-5', 'medium', 100, 50, ?, ?)",
                (aid, "2026-12-16T10:00:00Z", pkg_id),
            )
        mid = _store.add_message(aid, tid, "coach", "chat", f"hello {aid}", package_id=pkg_id)
        _store.add_action(aid, mid, "coach_profile", {"summary": f"card {aid}"})
        wid_coach = calendar.save_workout(aid, None, _workout("Coach Z2"), today, source="coach")
        wid_own = calendar.save_workout(aid, None, _workout("My Ride"), today, source="athlete")
        calendar.schedule(aid, wid_coach, date(2026, 12, 18), today, source="coach")  # tomorrow -> cleared for 1
        calendar.schedule(aid, wid_coach, date(2026, 12, 17), today, source="coach")  # today -> kept
        calendar.schedule(aid, wid_own, date(2026, 12, 19), today, source="athlete")  # athlete own -> kept
        trends.mark_break(aid, date(2026, 12, 20), date(2026, 12, 25), "training_break", "Holiday")  # future -> cleared
        trends.mark_break(aid, date(2026, 11, 1), date(2026, 11, 5), "training_break", "Old")  # past -> kept

    result = coach.start_again(1, today=today)
    assert result["profiles"] == 1
    assert result["threads"] == 1 and result["messages"] == 1 and result["actions"] == 1 and result["packages"] == 1
    assert result["coach_sessions"] == 1 and result["away_breaks"] == 1

    # Athlete 1: cleared items are gone (including coach_settings reset to defaults)
    assert athletes.coach_profile(1) is None
    assert athletes.coach_settings(1) == {
        "input_level": "suggestions",
        "detail": "standard",
        "encouragement": "measured",
    }
    assert _store.threads(1, ("activity", "general", "plan")) == []
    assert _store.actions(1) == []
    # Athlete 1: kept items remain intact
    assert athletes.profile(1)["name"] == "JP"
    assert athletes.values_on(1, today)["ftp"]["value"] == 250.0
    assert len(activities.list(1)) == 1
    with platform.connect() as conn:
        calls_1 = conn.execute("SELECT package_id, input_tokens FROM coach_calls WHERE athlete_id = 1").fetchall()
    assert len(calls_1) == 1 and calls_1[0]["package_id"] is None and calls_1[0]["input_tokens"] == 100
    remaining_sessions = calendar.sessions(1, date(2026, 12, 17), date(2026, 12, 25), today)
    assert sorted(s.local_date for s in remaining_sessions) == ["2026-12-17", "2026-12-19"]
    remaining_breaks = trends.breaks(1)
    assert [b["start_date"] for b in remaining_breaks] == ["2026-11-01"]

    # Athlete 2 (Sofia) is completely untouched
    assert athletes.coach_profile(2) is not None
    assert len(_store.threads(2, ("general",))) == 1
    assert len(calendar.sessions(2, date(2026, 12, 17), date(2026, 12, 25), today)) == 3
    assert len(trends.breaks(2)) == 2


def test_athlete_part_sends_compact_profile_without_dropped_sections():
    _setup_athlete(1, "JP")
    athletes.save_coach_profile(
        1,
        {
            "background": "- Old text",
            "availability": {"days": ["Monday"]},
            "indoor_setup": {"trainer": "Kickr", "power_source": "Pedals", "erg": True},
        },
        "onboarding",
    )
    part = _package.athlete_part(1, date(2026, 12, 17))
    assert "background" not in part["coach_profile"]
    assert "power_source" not in part["coach_profile"]["indoor_setup"]
