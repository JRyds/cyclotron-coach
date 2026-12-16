"""Tests for dataprofile._wins (Item 3: Recent wins, noise control, grouping, hidden rides)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.dataprofile import _wins, api as dataprofile
from cyclotron.platform import api as platform
from tests import fit_samples


def _ride(
    aid: int,
    day: date,
    *,
    name: str = "Ride",
    duration_s: float = 3600,
    distance_m: float = 30000,
    ascent_m: float = 300,
    kind: str = "endurance",
    best: dict | None = None,
    z2_blocks: list | None = None,
    hr_drift_pct: float | None = None,
    durability: list | None = None,
) -> dict:
    return {
        "id": aid,
        "day": day,
        "sport": "cycling",
        "name": name,
        "indoor": False,
        "duration_s": duration_s,
        "distance_m": distance_m,
        "ascent_m": ascent_m,
        "kind": kind,
        "best": {s: {"watts": w, "start_s": 0} for s, w in (best or {}).items()},
        "cycling": {
            "z2_blocks": z2_blocks or [],
            "hr_drift_pct": hr_drift_pct,
            "durability": durability or [],
        },
    }


def test_first_ride_creates_no_wins():
    today = date(2026, 12, 16)
    r1 = _ride(
        1,
        today,
        best={300: 290, 1200: 250},
        z2_blocks=[{"ef": 1.35, "temperature_c": 18.0}],
        hr_drift_pct=3.5,
        durability=[{"after_kj_per_kg": 15, "duration_s": 1200, "watts": 200}],
    )
    assert _wins.recent_wins([r1], today) == []


def test_each_win_kind_fires_and_groups_into_one_row_per_ride():
    today = date(2026, 12, 16)
    # Earlier ride sets baseline (>90 days ago for 90-day record test)
    r_old = _ride(1, today - timedelta(days=120), ascent_m=400, best={60: 420, 300: 280, 1200: 240})
    r_base = _ride(
        2,
        today - timedelta(days=30),
        duration_s=3600,
        distance_m=30000,
        ascent_m=400,
        best={60: 380, 300: 280, 1200: 240},
        z2_blocks=[{"ef": 1.35, "temperature_c": 17.5}],
        hr_drift_pct=3.8,
        durability=[{"after_kj_per_kg": 15, "duration_s": 1200, "watts": 200}],
    )
    # Newer ride beats multiple things at once -> grouped into ONE row
    r_big = _ride(
        3,
        today - timedelta(days=2),
        name="Big Valley Loop",
        duration_s=7200,
        distance_m=62000,
        ascent_m=950,
        best={60: 400, 300: 305, 1200: 260},  # 60s = 90d record (beats 380, below 420); 300 & 1200 = all-time
        z2_blocks=[{"ef": 1.44, "temperature_c": 19.0}],
        hr_drift_pct=2.1,
        durability=[{"after_kj_per_kg": 15, "duration_s": 1200, "watts": 218}],
    )
    rows = _wins.recent_wins([r_old, r_base, r_big], today)
    assert len(rows) == 1
    row = rows[0]
    assert row["activity_id"] == 3
    assert row["name"] == "Big Valley Loop"
    summary = row["summary"]
    assert "New all-time 5 min, 20 min power records (305 W, 260 W)" in summary
    assert "New 90-day 1 min power record (400 W)" in summary
    assert "Best Z2 block EF of this ride (1.44, 19.0°C)" in summary
    assert "Lowest steady-ride decoupling (2.1%)" in summary
    assert "Best 20 min durability after 15 kJ/kg (218 W)" in summary
    assert "Longest ride (62.0 km · 2:00:00)" in summary
    assert "Most climbing in a ride (950 m)" in summary


def test_hidden_rides_excluded_from_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("CYCLOTRON_DATA_DIR", str(tmp_path))
    platform.migrate_all()
    today = date(2026, 12, 16)

    def add(gid: str, day: date, dist: float):
        p = platform.data_path() / f"fit/1/{gid}.fit"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(fit_samples.ride())
        aid = activities.add_from_fit(1, gid, f"fit/1/{gid}.fit", {})
        with platform.connect() as conn:
            start = f"{day.isoformat()}T08:00:00+00:00"
            conn.execute(
                "UPDATE activities_items SET start_utc=?, start_local=?, local_date=?, distance_m=? WHERE id=?",
                (start, start, day.isoformat(), dist, aid),
            )
        analysis.process(1, aid)
        return aid

    add("w1", today - timedelta(days=5), 10000)
    aid2 = add("w2", today - timedelta(days=1), 50000)
    dp_shown = dataprofile.build(1, today)
    assert len(dp_shown["wins"]) == 1 and dp_shown["wins"][0]["activity_id"] == aid2

    activities.hide(1, aid2)
    dp_hidden = dataprofile.build(1, today)
    assert dp_hidden["wins"] == []
