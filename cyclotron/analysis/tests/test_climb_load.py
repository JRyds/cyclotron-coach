"""Average power, % FTP and heart rate on each climb (Activity page extras, item g)."""

from cyclotron.analysis import _efforts, api
from cyclotron.analysis.tests.test_process import add, athlete  # noqa: F401  (fixtures)
from tests import fit_samples

CLIMB = {"start_s": 2, "end_s": 6, "source": "ClimbPro"}


def test_climb_load_averages_the_climbs_own_seconds():
    series = {"power": [0, 0, 100, 200, 300, 200, 999], "hr": [0, 0, 120, 130, 140, 150, 199]}
    (c,) = _efforts.climb_load([CLIMB], series, 200)
    assert (c["avg_power_w"], c["pct_ftp"], c["avg_hr_bpm"]) == (200, 100, 135)
    assert c["source"] == "ClimbPro"  # the climb's own figures are kept


def test_climb_load_is_blank_where_nothing_was_recorded():
    (c,) = _efforts.climb_load([CLIMB], {"power": [None] * 7, "hr": []}, 200)
    assert (c["avg_power_w"], c["pct_ftp"], c["avg_hr_bpm"]) == (None, None, None)


def test_pct_ftp_is_blank_without_an_ftp():
    (c,) = _efforts.climb_load([CLIMB], {"power": [150] * 7}, None)
    assert c["avg_power_w"] == 150 and c["pct_ftp"] is None


def test_a_processed_ride_stores_them_on_its_climb(add, athlete):  # noqa: F811
    aid = add(fit_samples.hilly_ride())
    api.process(1, aid)
    climb = api.bundle(1, aid)[0]["cycling"]["climbs"][0]
    assert climb["avg_power_w"] == 160 and climb["pct_ftp"] == 80 and climb["avg_hr_bpm"] == 146
