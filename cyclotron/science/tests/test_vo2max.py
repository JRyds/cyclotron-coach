from dataclasses import dataclass
from datetime import date

from cyclotron.science import _vo2max as vo2max


@dataclass
class Ride:
    """The fields of v1's progress.Ride that vo2max.series reads."""

    day: date
    indoor: bool
    garmin: dict
    extras: dict


def ride(day, watts, weight):
    extras = {"best_efforts": {"300": watts} if watts else {}, "weight_used_kg": weight}
    return Ride(day=date.fromisoformat(day), indoor=True, garmin={}, extras=extras)


def test_sitko_equation():
    # 127 W at 68.2 kg is 1.86 W/kg: 16.6 + 8.87 x 1.862 = 33.1
    assert vo2max.estimate(127 / 68.2) == 33.1
    assert vo2max.estimate(4.0) == 52.1


def test_best_w_per_kg_in_six_weeks_with_the_weight_used_on_that_ride():
    rides = [ride("2026-10-01", 140, 70.0), ride("2026-11-20", 120, 68.0), ride("2026-11-25", 127, 68.2),
             ride("2026-11-26", 200, None)]  # fmt: skip
    out = {p["date"]: p for p in vo2max.series(rides, date(2026, 11, 30))}
    assert out["2026-10-01"]["value"] == vo2max.estimate(2.0)
    assert out["2026-11-25"]["from"] == "2026-11-25" and out["2026-11-25"]["watts"] == 127
    assert out["2026-11-30"]["value"] == vo2max.estimate(127 / 68.2)
    # 1 Oct has left the window by 30 Nov; the ride without a weight never counts
    assert "2026-11-26" not in out


def test_nothing_without_power_and_weight():
    assert vo2max.series([ride("2026-11-25", None, 68.0)], date(2026, 11, 30)) == []
    old = vo2max.series([ride("2026-09-01", 120, 68.0)], date(2026, 11, 30))
    assert old[-1]["value"] is None and old[0]["value"] is not None
