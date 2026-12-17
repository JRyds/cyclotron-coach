"""Tests for Part E: FTP suggestion line on Settings > Your numbers."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.trends import api as trends


def test_settings_numbers_ftp_suggestion_line_shown_and_hidden(signed_in, monkeypatch):
    athletes.add_value(1, "ftp", 250, "settings", date(2026, 10, 1))

    # On: 250 > 1.2 * 190 (228)
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 190, "from": "2026-12-10"}})
    resp_on = signed_in.get("/settings/numbers")
    assert resp_on.status_code == 200
    assert "Your rides suggest about 190 W (95% of your best 20 minutes on Thu 10 Dec 2026)." in resp_on.text

    # Off: 250 <= 1.2 * 215 (258)
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 215, "from": "2026-12-10"}})
    resp_off = signed_in.get("/settings/numbers")
    assert resp_off.status_code == 200
    assert "Your rides suggest about" not in resp_off.text

    # Missing estimate: hidden
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": None})
    resp_none = signed_in.get("/settings/numbers")
    assert resp_none.status_code == 200
    assert "Your rides suggest about" not in resp_none.text
