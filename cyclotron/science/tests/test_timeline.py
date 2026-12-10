"""Timer time (app/timeline.py): pauses from Garmin's timer events, the last value carrying on between records,
and a missing value staying missing (JP 26 Nov)."""

from cyclotron.science import _timeline as timeline


def rec(t, **values):
    return {"utc": t, **{timeline.FIELDS[k]: v for k, v in values.items()}}


def test_pauses_come_from_timer_events_only():
    records = [rec(t, power=100) for t in range(0, 10)] + [rec(t, power=200) for t in range(20, 30)]
    events = [(0, 0), (10, 4), (20, 0), (30, 4)]  # start, stop_all, start, stop_all
    line = timeline.build(records, events)
    assert len(line) == 20 and line.utc[10] == 20  # the 10-second pause is left out
    assert line.get("power") == [100] * 10 + [200] * 10
    # No timer events: the session runs from the first record to the last, gap included.
    assert len(timeline.build(records, [])) == 30


def test_last_value_carries_on_and_a_missing_value_stays_missing():
    records = [rec(0, hr=90), rec(6, hr=96), rec(12, hr=100, power=None)]
    line = timeline.build(records, [(0, 0), (15, 1)])
    assert line.get("hr") == [90] * 6 + [96] * 6 + [100] * 3  # smart recording: 6 s between records
    assert line.get("power") is None  # never recorded: no series at all
    dropout = timeline.build([rec(0, power=150), rec(1), rec(2, power=150)], [(0, 0), (3, 1)])
    assert dropout.get("power") == [150, None, 150]


def test_a_session_already_running_at_its_first_timer_event():
    """Multisport: the start belongs to the session before, so the second session's first timer event is a stop."""
    line = timeline.build([rec(t, power=180) for t in range(600, 610)], [(610, 4)])
    assert len(line) == 10


def test_window_means_need_half_their_seconds_and_timer_offsets():
    assert timeline.window_means([100, None, 100, None], 2) == [100.0, 100.0, 100.0]
    assert timeline.window_means([100, None, None, None], 3) == [None, None]
    spans = timeline.timer_spans([(0, 0), (10, 4), (20, 0), (30, 4)], 0, 29)
    assert spans == [(0, 10), (20, 30)] and timeline.timer_offset(spans, 25) == 15
