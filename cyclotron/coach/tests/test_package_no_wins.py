"""Verify that Recent wins in dataprofile are never sent to the coach."""

from datetime import date

from cyclotron.coach import _parts
from cyclotron.dataprofile import api as dataprofile


def test_coach_profile_part_identical_with_and_without_wins(monkeypatch):
    base = {
        "built": "2026-12-16",
        "history_starts": "2026-10-01",
        "athlete": {"weight": 72.0, "max_hr": 185},
        "records": {"all": {"300": {"watts": 310, "date": "2026-12-10", "activity_id": 5}}},
        "coverage": [],
        "typical": [],
        "aerobic": {},
        "capacity": {},
        "load": {},
        "recovery": {},
        "technique": {},
    }
    with_wins = {
        **base,
        "wins": [
            {
                "activity_id": 5,
                "date": "2026-12-10",
                "name": "Ride",
                "items": ["Longest ride"],
                "summary": "Longest ride",
            }
        ],
    }

    monkeypatch.setattr(dataprofile, "as_of", lambda a, d: dict(base))
    without_result = _parts.profile(1, date(2026, 12, 16))

    monkeypatch.setattr(dataprofile, "as_of", lambda a, d: dict(with_wins))
    with_result = _parts.profile(1, date(2026, 12, 16))

    assert "wins" not in with_result
    assert with_result == without_result
