"""D2 section 6: EF and decoupling for the whole ride and for Z2 blocks of 20 minutes or more."""

from cyclotron.science import _aerobic as a
from cyclotron.science import _steady_blocks as steady


def test_ef_and_z2_block_figures():
    power, hr = [150] * 2400, [120] * 1200 + [126] * 1200
    assert a.ef(power, hr) == round(150 / 123, 2)
    whole = a.whole_ride(power, hr, 1.0)
    # EF first half 150/120 = 1.25, second 150/126 = 1.1905: decoupling = 4.8%
    assert whole["decoupling_pct"] == 4.8 and whole["steady_ride"]
    assert not a.whole_ride(power, hr, 1.2)["steady_ride"]
    blocks = steady.find(power, hr, 230)  # Power Z2 at FTP 230 is 127-173 W
    found = a.z2_blocks(power, hr, blocks)
    assert len(found) == 1 and found[0]["duration_s"] >= 1200 and found[0]["ef"]


def test_short_z2_block_has_no_block_figures():
    power, hr = [150] * 900, [120] * 900
    assert a.z2_blocks(power, hr, steady.find(power, hr, 230)) == []
