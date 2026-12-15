"""Ports v1 tests/test_ride_parts.py::test_cycling_figures_add_parts_for_rides (annex E.3) to v2's own NP
(Part B 1), plus v2's additions. Made-up series only."""

from cyclotron.analysis import _cycling, _hr_check, _signals
from cyclotron.analysis._session import SessionData
from cyclotron.science import api as science


def _ride(*parts):
    power, hr = [], []
    for seconds, watts, bpm in parts:
        power += [watts] * seconds
        hr += [bpm] * seconds
    return power, hr


def _sd(power, hr, sub_sport=6, **series):
    line = science.Timeline(utc=list(range(1_800_000_000, 1_800_000_000 + len(power))),
                            series={"power": power, "hr": hr, **series})  # fmt: skip
    session = {"avg_power_w": 88, "avg_heart_rate_bpm": 130, "sub_sport": sub_sport, "sport": 2,
               "total_timer_time_s": len(power)}  # fmt: skip
    return SessionData(0, session, line, [(line.utc[0], line.utc[-1] + 1)], [], [], [], [], [], set())


def test_cycling_figures_add_parts_for_rides():
    power, hr = _ride((900, 80, 120), (300, 130, 165), (600, 80, 122))
    c = _cycling.figures(_sd(power, hr), 112, 186, None, "none", 70.0)
    np_w = science.normalized_power(power)
    assert c["indoor"] == 1 and c["np_w"] == round(np_w)
    assert c["variability_index"] == round(np_w / 88, 2) and c["efficiency_factor"] == round(np_w / 130, 2)
    assert science.breakdown(len(power), c["base"], c["efforts"]).startswith("Steady Z2 30 min with 1 × 5 min")
    assert c["suggested_tag"] is None
    best = {b["duration_s"]: b for b in c["best_power"]}
    assert best[300]["watts"] == 130 and best[300]["start_s"] >= 880 and best[15]
    assert c["power_zones"] and c["energy"]
    assert c["intensity_factor"] == round(np_w / 112, 3)
    assert c["tss"] == round(len(power) / 3600 * (np_w / 112) ** 2 * 100, 1)
    assert _cycling.figures(_sd(power, hr), None, 186, None, "none", None)["efforts"] == []


def test_efforts_carry_their_fields_and_w_prime():
    power, hr = _ride((600, 150, 130), (300, 320, 170), (600, 150, 132))
    c = _cycling.figures(_sd(power, hr), 250, 190, {"cp": 260, "w_prime_kj": 20.0}, "none", 70.0)
    effort = c["cp_efforts"][0]
    assert (effort["start_s"], effort["duration_s"], effort["kind"]) == (600, 300, "sustained")
    assert effort["pct_ftp"] == 128 and effort["pct_cp"] == 123 and effort["kj_before"] == 90.0
    assert effort["w_prime_used_kj"] == 13.5 and effort["avg_hr_bpm"] == 170 and effort["np_w"] == 320
    assert c["efforts"][0]["kind"] == "anaerobic" and c["matches"][0]["start_s"] == 600
    assert c["w_prime_low"]["at_s"] >= 600 and c["best_power"][0]["kj_per_kg_before"] is not None


def test_no_power_still_gets_a_base_from_heart_rate():
    power, hr = _ride((1800, 0, 125))
    c = _cycling.figures(_sd([None] * len(hr), hr), 200, 186, None, None, None)
    assert c["best_power"] == [] and c["base"] is not None


def test_if_signal_needs_an_hour_above_1_05():
    power = [270] * 3700
    assert round(_signals.best_np(power, 3600)) == 270
    assert _signals.best_np(power[:3000], 3600) is None


def _bundle(hr_z3_s, power_z3_s, total=1500, kind="endurance"):
    return {"hr": {"hr_zones": [(1, 0, 0, total - hr_z3_s), (3, 0, 0, hr_z3_s)]},
            "cycling": {"ftp_used_w": 200, "power_zones": [(1, 0, 0, total - power_z3_s), (3, 0, 0, power_z3_s)],
                        "hr_drift_pct": 4.0, "suggested_tag": kind, "base": "Steady Z2"}}  # fmt: skip


def test_hr_check_reads_the_data_not_the_label_and_a_note_answers_it():
    flagged = _hr_check.result(_bundle(600, 75), False, None)
    assert flagged.open and flagged.note is None
    assert _hr_check.result(_bundle(500, 75), False, None) is None  # under 35 points
    assert _hr_check.result(_bundle(600, 75, kind="threshold"), False, None) is None  # hard by the data
    assert _hr_check.result(_bundle(600, 75, total=1100), False, None) is None  # under 20 minutes
    answered = _hr_check.result(_bundle(600, 75, kind="easy"), True, "slept badly")
    assert not answered.open and answered.note == "slept badly"
    no_ftp = _bundle(600, 75)
    no_ftp["cycling"]["ftp_used_w"] = None
    assert _hr_check.result(no_ftp, False, None) is None


def test_kind_comes_from_the_data():
    assert _hr_check.kind(_bundle(0, 0)) == "endurance"
    mixed = _bundle(0, 0, kind=None)
    assert _hr_check.kind(mixed) == "mixed"
    mixed["cycling"]["base"] = None
    assert _hr_check.kind(mixed) is None and _hr_check.kind({}) is None


def test_indoor_zero_speed_with_power_still_counts_as_moving():
    from cyclotron.analysis._session import SessionData
    from cyclotron.science import api as science

    line = science.Timeline(utc=list(range(6)), series={"speed": [0.0] * 6, "power": [200, 200, 200, 0, 0, None]})
    base = dict(no=0, line=line, spans=[], laps=[], lap_starts=[], climbpro=[], stops=[], pauses=[], devices=set())
    indoor = SessionData(session={"sub_sport": 6}, **base)
    outdoor = SessionData(session={"sub_sport": 0}, **base)
    assert indoor.moving() == [True, True, True, False, False, False]
    assert outdoor.moving() == [False] * 6
