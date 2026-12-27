from cyclotron.science import _ride_parts as ride_parts


def _ride(*parts):
    """Build a one-second power and heart rate grid from (seconds, watts, bpm) parts."""
    power, hr = [], []
    for seconds, watts, bpm in parts:
        power += [watts] * seconds
        hr += [bpm] * seconds
    return power, hr


def test_steady_z2_ride_with_a_five_minute_effort():
    # FTP 112, max HR 186 (Z2 134-152)
    power, hr = _ride((900, 80, 120), (300, 130, 165), (600, 80, 122), (300, 0, 100))
    found = ride_parts.efforts(power, hr, 112)
    assert [e["kind"] for e in found] == ["vo2max"]
    assert 280 <= found[0]["duration_s"] <= 330 and found[0]["pct_ftp"] >= 106
    base = ride_parts.base(power, hr, 112, 186, found)
    assert base == "Steady Z2"
    assert ride_parts.breakdown(2100, base, found) == "Steady Z2 35 min with 1 × 5 min VO2 max"
    assert ride_parts.suggested_tag(base, found) is None  # one 5-minute effort isn't structure
    repeats = found + [dict(found[0], start_s=1500), dict(found[0], start_s=2000)]
    assert ride_parts.suggested_tag(base, repeats) == "vo2max"


def test_sweet_spot_blocks_sprints_and_titles():
    power, hr = _ride(
        (600, 70, 115),
        (600, 102, 150),
        (300, 70, 125),
        (600, 102, 152),
        (300, 70, 120),
        (8, 400, 140),
        (120, 70, 120),
        (8, 400, 140),
        (300, 60, 110),
    )
    found = ride_parts.efforts(power, hr, 112)
    kinds = [e["kind"] for e in found]
    assert kinds.count("sweet_spot") == 2 and kinds.count("sprint") == 2
    title = ride_parts.breakdown(len(power), ride_parts.base(power, hr, 112, 186, found), found)
    assert "2 × 10 min sweet spot" in title and "2 sprints" in title
    assert ride_parts.suggested_tag("Steady Z2", found) == "sweet_spot"


def test_easy_ride_and_no_ftp():
    power, hr = _ride((1800, 50, 100))
    assert ride_parts.efforts(power, hr, 112) == []
    assert ride_parts.base(power, hr, 112, 186, []) == "Easy"
    assert ride_parts.suggested_tag("Easy", []) == "easy"
    assert ride_parts.efforts(power, hr, None) == []
    # Without FTP the base comes from heart rate
    assert ride_parts.base(power, [140] * 1800, None, 186, []) == "Steady Z2"
    assert ride_parts.base(power, [120] * 1800, None, 186, []) == "Easy"


def test_energy_split_and_w_prime():
    power, _ = _ride((600, 80, 0), (300, 140, 0), (600, 80, 0))
    split = ride_parts.energy_split(power, 112, None)
    assert split["above_ftp_s"] == 300 and split["above_ftp_kj"] == 42.0
    assert "w_prime_used_kj" not in split
    split = ride_parts.energy_split(power, 112, {"cp": 110, "w_prime_kj": 12.0})
    # v1's differential refill gave 9.0 kJ (75%). Skiba 2012 (D3 section 6): DCP = 110 - 80 = 30 W,
    # tau = 546 x e^-0.3 + 316 = 720.5 s; spent = sum of 30 J x e^(-k/720.5), k = 0..299 = 7.4 kJ (61%).
    assert split["w_prime_used_kj"] == 7.4 and split["w_prime_used_pct"] == 61
    assert split["above_cp_kj"] == 9.0


def test_lap_effort_picks_the_manual_lap_nearest_a_test_length():
    laps = [
        {"lap": 1, "start_s": 0, "duration_s": 600, "avg_power": 75},
        {"lap": 2, "start_s": 600, "duration_s": 302.5, "avg_power": 128},
    ]
    assert ride_parts.lap_effort(laps, 300)["avg_power"] == 128
    assert ride_parts.lap_effort(laps, 1200) is None


def test_unstructured_efforts_get_no_suggestion():
    found = [
        {"kind": "tempo", "start_s": 0, "duration_s": 280},
        {"kind": "tempo", "start_s": 900, "duration_s": 190},
        {"kind": "vo2max", "start_s": 2000, "duration_s": 263},
    ]
    assert ride_parts.suggested_tag("Mixed", found) is None
    assert ride_parts.suggested_tag("Steady Z2", [{"kind": "sprint", "start_s": 0, "duration_s": 8}]) == "endurance"
