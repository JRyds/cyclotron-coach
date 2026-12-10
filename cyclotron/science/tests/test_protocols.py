"""D2 sections 10 and 18: test protocols and the FTP rating."""

from cyclotron.science import _protocols as p


def test_protocols():
    assert p.from_20min(260) == 247
    assert p.from_8min(280, 290) == 261
    assert p.from_ramp(340) == 255
    assert p.from_progression(251.4) == 251


def test_ftp_rating_bands_including_the_corrected_men_untrained_line():
    assert p.ftp_rating(250, 70, "male") == {"w_per_kg": 3.57, "band": "Good"}
    assert p.ftp_rating(150, 70, "male")["band"] == "Untrained"  # 2.14 W/kg: under 2.23 (v1 said under 1.90)
    assert p.ftp_rating(140, 70, "female")["band"] == "Fair"  # 2.00
    assert p.ftp_rating(250, None, "male") is None
