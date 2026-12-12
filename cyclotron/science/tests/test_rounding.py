"""Figures shown half up at the precision shown, as Garmin Connect shows them (ACT-026, G47)."""

import pytest

from cyclotron.science._rounding import clock, dec, hm, km, num, rounded, time_of_day, whole

EDGES = [(59.65, 1, "59.7"), (0.05, 1, "0.1"), (-0.25, 1, "-0.3"), (2.675, 2, "2.68"), (2.5, 0, "3"), (-0.04, 1, "0.0")]


@pytest.mark.parametrize(("value", "digits", "shown"), EDGES)
def test_dec_rounds_the_figure_half_up(value, digits, shown):
    assert dec(value, digits) == shown


def test_whole_rounded_and_text_helpers():
    assert whole(2.5) == 3 and whole(3.5) == 4 and whole(-2.5) == -3  # never banker's rounding
    assert rounded(7.25, 1) == 7.3 and rounded(118.5) == 119
    assert dec(1234.5, 0) == "1,235" and dec(1234.5, 0, commas=False) == "1235" and dec(0.05, 1, sign=True) == "+0.1"
    assert num(None) == "–" and num(59.65, "kg", 1) == "59.7 kg"
    assert clock(3599.5) == "1:00:00" and clock(89.5) == "1:30"
    assert hm(4500) == "1h 15m" and time_of_day(84000) == "23:20" and km(825) == "0.8 km" and km(850) == "0.9 km"
