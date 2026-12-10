"""Ports the unit part of v1 tests/test_steady_blocks.py (annex C.6, E.9). The made-up FIT file part
is ported to analysis, which now runs files through processing."""

from cyclotron.science import _steady_blocks as steady_blocks

FTP = 112  # Z2 62-83 W; quality band 85.1-117.6 W; sweet spot 98.6-105.3 W


def _blocks(power, hr):
    return [(b["level"], b["start_s"], b["duration_s"]) for b in steady_blocks.find(power, hr, FTP)]


def test_stretches_end_after_more_than_30_seconds_out_of_band():
    inside = [True] * 100 + [False] * 30 + [True] * 50 + [False] * 31 + [True] * 10
    assert steady_blocks.stretches(inside) == [(0, 180), (211, 221)]


def test_quality_levels_from_average_power():
    assert steady_blocks.quality_level(90, FTP) == "tempo"  # 80%
    assert steady_blocks.quality_level(102, FTP) == "sweet_spot"  # 91%
    assert steady_blocks.quality_level(110, FTP) == "threshold"  # 98%
    assert steady_blocks.quality_level(80, FTP) is None and steady_blocks.quality_level(120, FTP) is None


def test_a_z2_ride_is_one_z2_block_measured_from_minute_2():
    power, hr = [75] * 1800, [118] * 1800
    found = steady_blocks.find(power, hr, FTP)
    assert [(b["level"], b["duration_s"]) for b in found] == [("z2", 1800)]
    assert found[0]["measured_from_s"] == 120 and found[0]["avg_power_w"] == 75 and found[0]["avg_hr_bpm"] == 118


def test_three_by_five_sweet_spot_and_two_by_eight_threshold():
    easy, hr_easy = [50] * 300, [100] * 300
    power = easy + ([102] * 300 + [50] * 180) * 3
    hr = hr_easy + ([140] * 300 + [110] * 180) * 3
    assert [b[0] for b in _blocks(power, hr)] == ["sweet_spot"] * 3
    power = easy + ([110] * 480 + [50] * 240) * 2
    hr = hr_easy + ([150] * 480 + [110] * 240) * 2
    found = _blocks(power, hr)
    assert [b[0] for b in found] == ["threshold"] * 2 and all(470 <= b[2] <= 495 for b in found)


def test_short_blocks_missing_heart_rate_and_no_ftp_give_nothing():
    assert _blocks([102] * 170 + [50] * 300, [140] * 470) == []  # under 3 minutes
    assert _blocks([110] * 290 + [50] * 300, [150] * 590) == []  # threshold under 5 minutes
    assert _blocks([75] * 1200, [118] * 300 + [None] * 900) == []  # heart rate under 90% of the measured part
    assert steady_blocks.find([75] * 1200, [118] * 1200, None) == []
