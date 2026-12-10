"""Writing daily rows from processed activities (ports v1 test_trends.py's update tests)."""

from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.platform import api as platform
from cyclotron.trends import api
from tests import fit_samples

DAY = date(2026, 1, 5)


@pytest.fixture
def ride():
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    athletes.add_value(1, "ftp", 200, "onboarding", DAY)
    athletes.add_value(1, "max_hr", 186, "onboarding", DAY)
    path = platform.data_path() / "fit/1/1.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, "1", "fit/1/1.fit", {})
    analysis.process(1, aid)
    return aid


def test_days_are_written_from_the_first_activity_to_today(ride):
    assert api.refresh_from(1, None, today=date(2026, 1, 25)) == 21
    first = api.day(1, DAY)
    assert first["settling"] == 1 and first["set_hr"] is not None and first["intensity"]["7"]["low"] >= 0
    assert first["estimated_ftp"]["from"] == DAY.isoformat()  # 95% of the 20-minute ride
    assert api.series(1, DAY, date(2026, 1, 6))[1]["load_7d"] == first["load_7d"]


def test_a_past_day_is_only_written_again_for_late_information(ride):
    api.refresh_from(1, None, today=date(2026, 1, 10))
    assert api.refresh_from(1, None, today=date(2026, 1, 10)) == 1  # today only
    assert api.refresh_from(1, date(2026, 1, 8), today=date(2026, 1, 10)) == 3


def test_a_long_gap_is_a_break_until_answered_and_the_athlete_can_mark_one(ride):
    api.refresh_from(1, None, today=date(2026, 1, 30))
    assert api.breaks(1) == []  # no later activity yet, so no gap closed
    api.mark_break(1, date(2026, 1, 10), date(2026, 1, 12), "illness", "flu")
    (b,) = api.breaks(1)
    assert (b["kind"], b["found_by"], b["notes"]) == ("illness", "athlete", "flu")
    with pytest.raises(ValueError):
        api.mark_break(1, date(2026, 1, 12), date(2026, 1, 10), "illness")


def test_power_curve_and_direction(ride):
    curve = api.power_curve(1, DAY)
    assert set(curve) == {30, 90, 365} and curve[30][60]["date"] == DAY.isoformat()
    assert api.power_curve(1, date(2027, 6, 1))[30] == {}
    assert (api.direction(103, 100), api.direction(101, 100), api.direction(97, 100)) == ("up", "flat", "down")
