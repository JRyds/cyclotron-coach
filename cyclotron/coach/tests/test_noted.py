"""Tests for coach.noted_activities (used by calendar's intent-copy rule, M2 decision 2)."""

from cyclotron.coach import _store, api as coach


def test_noted_activities_lists_only_activities_with_a_note():
    t1 = _store.thread_for(1, "activity", 101)
    _store.add_message(1, t1, "coach", "question", "How did it feel?")
    assert coach.noted_activities(1) == frozenset()

    _store.add_message(1, t1, "coach", "note", "Solid aerobic work.")
    t2 = _store.thread_for(1, "activity", 102)
    _store.add_message(1, t2, "coach", "note", "Good intervals.")
    t_gen = _store.new_thread(1, "general")
    _store.add_message(1, t_gen, "coach", "note", "General chat note.")

    assert coach.noted_activities(1) == frozenset({101, 102})
    assert coach.noted_activities(2) == frozenset()
