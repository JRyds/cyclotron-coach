"""The activity as sections for the coach (app/sections.py, D0136, COA-NOTE-008). Series are made up here."""

from cyclotron.science import _sections as sections


def road(*stretches, speed: float = 7.0) -> dict:
    """Per-second series over stretches of (metres, grade %), at a steady speed, with power 100 W on the flat and
    200 W uphill."""
    distance, altitude, power = [], [], []
    d, a = 0.0, 50.0
    for metres, grade in stretches:
        for _ in range(int(metres / speed)):
            distance.append(d)
            altitude.append(round(a, 2))
            power.append(200 if grade > 0 else 100)
            d += speed
            a += speed * grade / 100
    n = len(distance)
    return {"distance": distance, "altitude": altitude, "speed": [speed] * n, "power": power, "hr": [130] * n}


def kinds(series: dict, **extra) -> list[tuple[str, int]]:
    """(kind, metres) of each section."""
    out = sections.build(sections.Inputs(sport="cycling", indoor=False, series=series, ftp=112, **extra))
    return [(s["kind"], round(s["length_m"] or 0)) for s in out["sections"]]


def test_a_bridge_after_a_gentle_drag_is_a_short_rise_with_the_drag_trimmed():
    """A 500 m drag at 0.8% then 180 m at 6% (+10.8 m). The drag never reaches 3%; the bridge does."""
    found = kinds(road((700, 0), (500, 0.8), (180, 6), (700, 0)))
    rises = [m for k, m in found if k == "rise"]
    assert len(rises) == 1 and 150 <= rises[0] <= 250  # the bridge, plus the drag's last few metres into it


def test_climb_rule_is_20m_gain_at_3pct_grade():
    """Climbs require >= 20 m elevation gain at >= 3% grade (no 500 m length floor); 10-19.9 m is a short rise."""
    assert any(k == "climb" for k, _ in kinds(road((300, 0), (300, 8), (300, 0))))  # 24 m gain -> climb
    assert any(k == "climb" for k, _ in kinds(road((300, 0), (504, 7), (300, 0))))  # 35 m gain -> climb
    assert any(k == "climb" for k, _ in kinds(road((300, 0), (450, 15), (300, 0))))  # 67 m gain -> climb
    assert [k for k, _ in kinds(road((300, 0), (500, 3.2), (300, 0))) if k in ("climb", "rise")] == ["rise"]  # 16 m
    assert [k for k, _ in kinds(road((300, 0), (600, 2), (300, 0))) if k in ("climb", "rise")] == []  # < 3%


def test_descents_and_drops_mirror_climbs_and_rises():
    found = [k for k, _ in kinds(road((300, 0), (800, -5), (300, 0), (200, 6), (300, 0), (200, -6), (300, 0)))]
    assert "descent" in found and "drop" in found and "rise" in found


def test_less_than_10_metres_is_not_a_rise():
    assert [k for k, _ in kinds(road((300, 0), (100, 5), (300, 0)))] == ["flat"]


def test_standing_still_never_makes_a_rise():
    """Barometric drift while stopped: altitude moves, distance and speed don't."""
    series = road((300, 0))
    n = 120
    series["distance"] += [series["distance"][-1]] * n
    series["altitude"] += [series["altitude"][-1] + i / 20 for i in range(n)]
    series["speed"] += [0.0] * n
    series["power"] += [0] * n
    series["hr"] += [110] * n
    series2 = road((300, 0))
    last = series["distance"][-1]
    series["distance"] += [last + d for d in series2["distance"]]
    series["altitude"] += [series["altitude"][-1]] * len(series2["distance"])
    for key in ("speed", "power", "hr"):
        series[key] += series2[key]
    assert [k for k, _ in kinds(series)] == ["flat"]


def test_steeper_than_any_road_is_noise():
    """37.45% is the steepest road on record: a jump steeper than that is elevation noise."""
    series = road((300, 0), (300, 0))
    half = len(series["altitude"]) // 2
    series["altitude"] = [a + (8 if i >= half else 0) for i, a in enumerate(series["altitude"])]
    assert [k for k, _ in kinds(series)] == ["flat"]


def test_climbpro_climbs_come_first_and_take_in_what_lies_inside_them():
    series = road((300, 0), (200, 6), (100, -4), (200, 6), (300, 0))
    plain = [k for k, _ in kinds(series)]
    assert plain.count("rise") == 2
    start, end = int(300 / 7), int(800 / 7)
    with_garmin = sections.build(
        sections.Inputs(sport="cycling", indoor=False, series=series, ftp=112, climbpro=[(start, end)])
    )["sections"]
    climbs = [s for s in with_garmin if s["kind"] == "climb"]
    assert len(climbs) == 1 and climbs[0]["source"] == "ClimbPro"
    assert not any(s["kind"] == "rise" for s in with_garmin)


def test_efforts_stops_and_pauses_are_placed_in_their_sections():
    series = road((700, 0), (300, 6), (700, 0))
    climb_at = next(i for i, p in enumerate(series["power"]) if p == 200)
    out = sections.build(
        sections.Inputs(
            sport="cycling",
            indoor=False,
            series=series,
            ftp=112,
            efforts=[{"start_s": climb_at + 5, "duration_s": 30}],
            stops=[{"at_s": 20, "seconds": 300, "width_s": 0, "kind": "paused"}],
            pauses=[20],
        )
    )
    rise = next(s for s in out["sections"] if s["kind"] in ("rise", "climb"))
    assert rise["efforts"] == [1]
    assert out["stops"][0]["section"] == 1 and out["sections"][0]["pauses"] == 1


def test_standing_still_with_the_timer_running_is_a_stop_section():
    series = road((700, 0), (700, 0))
    out = sections.build(
        sections.Inputs(
            sport="cycling",
            indoor=False,
            series=series,
            ftp=112,
            stops=[{"at_s": 50, "seconds": 200, "width_s": 20, "kind": "still"}],
        )  # fmt: skip
    )
    assert [s["kind"] for s in out["sections"]] == ["flat", "stop", "flat"]


def test_section_figures_follow_the_sport():
    series = road((300, 0), (600, 5), (300, 0))
    climb = next(s for s in sections.build(sections.Inputs(sport="cycling", indoor=False, series=series, ftp=112,
                 max_hr=186, weight_kg=68.0))["sections"] if s["kind"] == "climb")  # fmt: skip
    assert 195 <= climb["avg_power"] <= 200 and climb["wkg"] == climb["avg_power"] / 68
    assert climb["power_zone"] == 7  # 178% of 112 W
    assert "np" not in climb  # under 5 minutes
    assert 4.5 <= climb["grade_pct"] <= 5.5 and climb["hr_zone_end"] is not None
    run = sections.build(sections.Inputs(sport="running", indoor=False, series=series))["sections"]
    assert all("avg_power" not in s for s in run)


def test_indoors_the_sections_are_the_laps_or_the_steady_blocks():
    n = 1800
    series = {"power": [80] * n, "hr": [120] * n, "cadence": [85] * n}
    laps = sections.build(sections.Inputs(sport="cycling", indoor=True, series=series, ftp=112, laps=[0, 600, 1200],
                                          lap_noun="step"))  # fmt: skip
    assert [(s["kind"], s["number"]) for s in laps["sections"]] == [("step", 1), ("step", 2), ("step", 3)]
    blocks = sections.build(sections.Inputs(sport="cycling", indoor=True, series=series, ftp=112))
    assert [s["kind"] for s in blocks["sections"]] == ["steady"] and blocks["sections"][0]["level"] == "z2"


def test_parts_are_thirds_below_three_hours_and_hours_from_three():
    short = sections.build(sections.Inputs(sport="cycling", indoor=True, series={"power": [100] * 3600}, ftp=112))
    assert [p["part"] for p in short["parts"]] == ["third"] * 3
    long = sections.build(sections.Inputs(sport="cycling", indoor=True, series={"power": [100] * 11000}, ftp=112))
    assert [p["part"] for p in long["parts"]] == ["hour"] * 4 and long["parts"][-1]["time_s"] == 11000 - 3 * 3600
