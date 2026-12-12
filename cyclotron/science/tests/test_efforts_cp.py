"""D2 section 5: sustained and maximal efforts from the CP model, and matches."""

from cyclotron.science import _efforts_cp as e

CP, W_PRIME_KJ, FTP = 250, 20.0, 250


def test_maximal_and_sustained_longest_first_without_overlap():
    # 5 min at 320 W: the CP-model limit for 300 s is 20000/300 + 250 = 316.7 W, so it is maximal (101%).
    # 10 min at 240 W: limit 283.3 W, 85% is 240.8 W: not enough. 10 min at 245 W: 86%, sustained.
    power = [150] * 300 + [320] * 300 + [150] * 600 + [245] * 600 + [150] * 300
    found = e.cp_efforts(power, CP, W_PRIME_KJ)
    kinds = [(f["kind"], f["duration_s"]) for f in found]
    assert ("maximal", 300) in kinds and ("sustained", 600) in kinds
    spans = sorted((f["start_s"], f["start_s"] + f["duration_s"]) for f in found)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:], strict=False))  # no overlap
    assert all(f["duration_s"] >= 60 for f in found)


def test_easy_ride_has_none_and_no_cp_means_none():
    assert e.cp_efforts([150] * 3600, CP, W_PRIME_KJ) == []
    assert e.cp_efforts([400] * 600, None, W_PRIME_KJ) == []


def test_matches_are_a_minute_or_more_20_percent_over_ftp():
    power = [150] * 120 + [310] * 70 + [150] * 120 + [310] * 50 + [150] * 60
    found = e.matches(power, FTP)
    assert [(m["start_s"], m["duration_s"], m["pct_ftp"]) for m in found][0][2] >= 120
    assert all(m["duration_s"] >= 60 for m in found) and len(found) == 1  # 50 s is too short
