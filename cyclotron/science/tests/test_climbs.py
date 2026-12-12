"""D2 section 5: own climbs by Garmin's rule on 3 m-smoothed altitude."""

from cyclotron.science import _climbs as c


def test_garmin_climb_rule_and_categories():
    # 2 km at 5%: score 5 x 2000 = 10,000, Cat 4. Then 1 km down 10 m, then 400 m at 8% (too short).
    distance = [i * 5.0 for i in range(681)]
    altitude = [d * 0.05 if d <= 2000 else (100 - (d - 2000) * 0.01 if d <= 3000 else 90 + (d - 3000) * 0.08)
                for d in distance]  # fmt: skip
    found = c.find(distance, altitude)
    assert len(found) == 1
    climb = found[0]
    assert climb["length_m"] == 2000 and climb["grade_pct"] == 5.0 and climb["category"] == "Cat 4"


def test_hysteresis_ignores_small_wiggles():
    altitude = [0, 1, 0, 2, 1, 2.5, 10, 9, 20]
    turns = c.turning_points(altitude)
    assert turns[0] == 0 and turns[-1] == len(altitude) - 1 and len(turns) == 2


def test_categories():
    assert c.category(1600) is None and c.category(8001) == "Cat 4" and c.category(80001) == "HC"
