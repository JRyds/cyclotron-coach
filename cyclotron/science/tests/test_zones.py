"""Zone edges as Garmin's files have them (P2 design note 2.1, PRO-004, PRO-005, G10, G11)."""

import pytest

from cyclotron.science import _zones as zones


def test_half_up_rounding_in_whole_numbers():
    # Sofia's older files at max HR 195: 70% is 136.5, written as 137; 90% is 175.5, written as 176.
    assert zones.half_up(195, 70) == 137 and zones.half_up(195, 90) == 176
    assert round(195 * 70 / 100) == 136  # Python's round() would send it to the even neighbour
    assert zones.half_up(112, 55) == 62 and zones.half_up(120, 75) == 90
    with pytest.raises(ValueError):
        zones.half_up(-1, 50)


@pytest.mark.parametrize(
    ("ftp", "starts"),
    [
        (112, [62, 84, 101, 118, 134, 168]),  # JP's 25 Nov file: Garmin's power boundaries
        (115, [63, 86, 104, 121, 138, 173]),  # 63.25, 86.25, 103.5 → 104, 120.75, 138, 172.5 → 173
        (120, [66, 90, 108, 126, 144, 180]),
    ],
)
def test_power_zone_starts(ftp, starts):
    assert zones.power_starts(ftp) == starts


def test_power_zone_ranges_at_112_w():
    ranges = [zones.power_range(z, 112) for z in range(8)]
    assert ranges == [(0, 0), (1, 61), (62, 83), (84, 100), (101, 117), (118, 133), (134, 167), (168, None)]
    assert zones.power_range(3, None) == (None, None)
    with pytest.raises(ValueError):
        zones.power_range(8, 112)


def test_a_power_reading_at_a_boundary_goes_in_the_higher_zone():
    assert [zones.power_zone(w, 112) for w in (0, 1, 61, 62, 83, 84, 100, 101, 117, 118, 133, 134, 167, 168)] == [
        0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7,
    ]  # fmt: skip
    assert zones.power_zone(61.6, 112) == 1 and zones.power_zone(83.5, 112) == 2  # averages between whole watts
    assert zones.power_zone_seconds([0, 61, 62, None, 168], 112) == [1, 1, 1, 0, 0, 0, 0, 1]
    assert zones.power_zone_seconds([None, None], 112) is None and zones.power_zone_seconds([100], None) is None


@pytest.mark.parametrize(
    ("max_hr", "floors"),
    [
        (186, [102, 134, 153, 162, 171, 186]),
        (190, [105, 137, 156, 165, 175, 190]),  # 55% of 190 = 104.5 → 105 (half-up)
        (195, [107, 140, 160, 170, 179, 195]),
        (201, [111, 145, 165, 175, 185, 201]),  # conversational Z2 145-164 bpm
    ],
)
def test_hr_floors(max_hr, floors):
    assert zones.hr_floors(max_hr) == floors


def test_hr_zone_of_a_reading_and_shown_ranges():
    assert [zones.hr_zone(b, 186) for b in (101, 102, 133, 134, 152, 153, 161, 162, 170, 171, 186, 187)] == [
        0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6,
    ]  # fmt: skip
    assert [zones.hr_range(z, 186) for z in range(7)] == [
        (None, 101), (102, 133), (134, 152), (153, 161), (162, 170), (171, 186), (187, None),
    ]  # fmt: skip
    assert zones.hr_range(2, 195) == (140, 159)
    assert zones.hr_zone_seconds([101, 102, None, 187], 186) == [1, 1, 0, 0, 0, 0, 1]
    assert zones.hr_zone_seconds([None], 186) is None and zones.hr_zone_seconds([120], None) is None


def test_execution_counts_a_zone_target_by_zone_so_averages_between_whole_watts_count():
    from cyclotron.science import _execution as execution

    assert execution._inside(83.5, "power", 2, 62, 83, 112, None)  # 3-second power between 83 and 84 W is Z2
    assert not execution._inside(84.0, "power", 2, 62, 83, 112, None)
    assert execution._inside(152, "hr", 2, 134, 152, None, 186) and not execution._inside(
        153, "hr", 2, 134, 152, None, 186
    )
    assert execution._inside(105.0, "power", None, 99, 105, 112, None)  # custom range: both ends included
