"""Intensity mix bands, target ranges and the + / − marker (app/intensity.py)."""

import pytest

from cyclotron.science import _intensity as intensity


def day(low4, high4, above4, low7=0.0, high7=0.0, above7=0.0) -> dict:
    return {"low_4w_s": low4, "high_4w_s": high4, "above_4w_s": above4,
            "low_7d_s": low7, "high_7d_s": high7, "above_7d_s": above7}  # fmt: skip


def test_bands_come_top_down_with_shares_and_the_chosen_ranges():
    found = intensity.bands(day(7000, 2000, 1000), "pyramidal")
    assert [b.key for b in found] == ["above", "high", "low"]
    assert [round(b.share) for b in found] == [10, 20, 70]
    assert all(b.in_range for b in found)
    assert intensity.headline(found) == "Within your target mix"


def test_no_mix_means_no_ranges_and_no_headline():
    found = intensity.bands(day(7000, 2000, 1000), None)
    assert all(b.target is None and b.in_range is None for b in found)
    assert intensity.headline(found) is None


def test_headline_names_the_band_furthest_outside():
    found = intensity.bands(day(9000, 400, 600), "pyramidal")  # high aerobic 4%, 8 points short
    assert intensity.headline(found) == "Short of high aerobic"
    found = intensity.bands(day(4500, 3500, 2000), "threshold")  # above threshold 20%, 8 over
    assert intensity.headline(found) == "More than your target of above threshold"


def test_one_session_above_threshold_in_an_ordinary_week_shows_a_plus():
    # 4 weeks: 20 h, 3% above threshold. This week: 5 h with one 15-minute block above threshold (5%).
    found = {b.key: b for b in intensity.bands(day(62000, 7800, 2200, 15000, 2100, 900), "pyramidal")}
    assert found["above"].shift == "up"


@pytest.mark.parametrize(("week", "weeks4", "out"), [(5.0, 3.0, "up"), (1.0, 3.0, "down"), (4.0, 3.0, None), (4.5, 3.0, "up"),
                                                       (None, 3.0, None)])  # fmt: skip
def test_shift_needs_one_and_a_half_points(week, weeks4, out):
    assert intensity.shift(week, weeks4) is out


def test_nothing_this_week_shows_no_marker():
    assert all(b.shift is None for b in intensity.bands(day(7000, 2000, 1000), "pyramidal"))
