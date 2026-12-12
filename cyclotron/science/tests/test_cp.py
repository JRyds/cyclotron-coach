"""D2 section 7: CP fit and W' balance (Skiba 2012)."""

import math

from cyclotron.science import _cp as cp


def test_three_point_fit_recovers_cp_and_w_prime():
    # Made-up rider with CP 250 W and W' 20 kJ: P(t) = 20000/t + 250.
    points = [(t, 20000 / t + 250) for t in cp.CP_TEST_SECONDS]
    assert cp.fit(points) == {"cp": 250, "w_prime_kj": 20.0}
    assert cp.fit([(180, 300)]) is None  # one duration is not a line


def test_w_prime_balance_spends_above_cp_and_refills_below():
    power = [350] * 60 + [150] * 600
    balance = cp.w_prime_balance(power, 250, 20000)
    tau = 546 * math.exp(-0.01 * 100) + 316  # DCP = 250 - 150 = 100 W
    assert round(cp.tau(power, 250), 1) == round(tau, 1)
    low = cp.low_point(balance, 20000)
    assert low["at_s"] == 59 and 5.0 < low["used_kj"] <= 6.0  # 60 s x 100 W = 6 kJ, less what refilled meanwhile
    assert balance[-1] > balance[59]  # refills below CP
    assert cp.used_in(balance, 20000, 0, 60) == low["used_kj"]


def test_no_cp_no_balance():
    assert cp.w_prime_balance([300] * 10, None, 20000) == []
