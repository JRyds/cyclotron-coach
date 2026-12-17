"""Dev-only seed script (M3 slice 4 D): write one valid two-week plan card for athlete 1.

Run only by hand against a test copy (never imported or run by the app):
    CYCLOTRON_DATA_DIR=<temp folder> python tools/seed_plan_card.py

Refuses to run unless CYCLOTRON_DATA_DIR is set and is not a production/server data folder.
Costs nothing and makes no coach/API call.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cyclotron.activities import api as activities  # noqa: E402
from cyclotron.athletes import api as athletes  # noqa: E402
from cyclotron.calendar import api as calendar  # noqa: E402
from cyclotron.coach import _plan, _plan_checks, _store  # noqa: E402
from cyclotron.platform import api as platform  # noqa: E402

BLOCKED_DIR_NAMES = {"data", "cyclotron-data", "prod", "production", "live"}


def _guard_data_dir() -> Path:
    raw = (os.environ.get("CYCLOTRON_DATA_DIR") or "").strip()
    if not raw:
        sys.exit("Refusing to run: CYCLOTRON_DATA_DIR must be set to a test copy folder.")
    resolved = Path(raw).resolve()
    if resolved == Path("/data") or resolved.name.lower() in BLOCKED_DIR_NAMES or "192.168.1.30" in str(resolved):
        sys.exit(f"Refusing to run: {resolved} looks like a real server data folder.")
    return resolved


def _easy_workout() -> dict:
    return {
        "name": "Easy Aerobic Spin",
        "intent": "easy",
        "items": [
            {
                "item": "step",
                "type": "warmup",
                "duration_kind": "time",
                "duration_s": 600,
                "target": {"kind": "power_pct_ftp", "low_pct": 50, "high_pct": 60},
            },
            {
                "item": "step",
                "type": "active",
                "duration_kind": "time",
                "duration_s": 1800,
                "target": {"kind": "power_pct_ftp", "low_pct": 60, "high_pct": 70},
            },
            {
                "item": "step",
                "type": "cooldown",
                "duration_kind": "time",
                "duration_s": 300,
                "target": {"kind": "power_pct_ftp", "low_pct": 45, "high_pct": 55},
            },
        ],
    }


def _tempo_workout() -> dict:
    return {
        "name": "Steady Tempo 2x12",
        "intent": "steady",
        "items": [
            {
                "item": "step",
                "type": "warmup",
                "duration_kind": "time",
                "duration_s": 600,
                "target": {"kind": "power_pct_ftp", "low_pct": 55, "high_pct": 65},
            },
            {
                "item": "repeat",
                "count": 2,
                "steps": [
                    {
                        "item": "step",
                        "type": "active",
                        "duration_kind": "time",
                        "duration_s": 720,
                        "target": {"kind": "power_pct_ftp", "low_pct": 80, "high_pct": 88},
                    },
                    {
                        "item": "step",
                        "type": "recover",
                        "duration_kind": "time",
                        "duration_s": 240,
                        "target": {"kind": "power_pct_ftp", "low_pct": 50, "high_pct": 60},
                    },
                ],
            },
            {
                "item": "step",
                "type": "cooldown",
                "duration_kind": "time",
                "duration_s": 600,
                "target": {"kind": "power_pct_ftp", "low_pct": 45, "high_pct": 55},
            },
        ],
    }


def _vo2_workout() -> dict:
    return {
        "name": "VO2 Max 4x3",
        "intent": "hard",
        "items": [
            {
                "item": "step",
                "type": "warmup",
                "duration_kind": "time",
                "duration_s": 600,
                "target": {"kind": "power_pct_ftp", "low_pct": 55, "high_pct": 65},
            },
            {
                "item": "repeat",
                "count": 4,
                "steps": [
                    {
                        "item": "step",
                        "type": "active",
                        "duration_kind": "time",
                        "duration_s": 180,
                        "target": {"kind": "power_pct_ftp", "low_pct": 106, "high_pct": 115},
                    },
                    {
                        "item": "step",
                        "type": "recover",
                        "duration_kind": "time",
                        "duration_s": 180,
                        "target": {"kind": "power_pct_ftp", "low_pct": 50, "high_pct": 60},
                    },
                ],
            },
            {
                "item": "step",
                "type": "cooldown",
                "duration_kind": "time",
                "duration_s": 600,
                "target": {"kind": "power_pct_ftp", "low_pct": 45, "high_pct": 55},
            },
        ],
    }


def seed(athlete_id: int = 1) -> tuple[int, int]:
    """Seed one valid two-week plan card (3 adds, 1 move, 1 remove) for athlete_id."""
    if athletes.profile(athlete_id) is None:
        raise RuntimeError(f"Athlete {athlete_id} does not exist yet. Sign up and finish setup first.")
    today = datetime.now(athletes.zone(athlete_id)).date()
    win_start, win_end = calendar.window(today)
    this_monday = today - timedelta(days=today.weekday())
    next_monday = this_monday + timedelta(days=7)

    # Seed two existing sessions in next week so the card has 1 athlete-placed move and 1 coach remove
    move_wid = calendar.save_workout(athlete_id, None, _easy_workout(), today, source="athlete")
    move_sid = calendar.schedule(athlete_id, move_wid, next_monday + timedelta(days=1), today, source="athlete")
    remove_wid = calendar.save_workout(athlete_id, None, _tempo_workout(), today, source="coach")
    remove_sid = calendar.schedule(athlete_id, remove_wid, next_monday + timedelta(days=4), today, source="coach")

    lookback = (today - timedelta(days=42)).isoformat()
    recent_rides = [
        a for a in activities.list(athlete_id, start=lookback, end=today.isoformat()) if a.get("sport") == "cycling"
    ]
    basis = {"ride": recent_rides[0]["id"]} if recent_rides else {"typical_week": True}

    coach_plan = _plan.CoachPlan.model_validate(
        {
            "window": {"from": win_start.isoformat(), "to": win_end.isoformat()},
            "weeks": [
                {
                    "start": this_monday.isoformat(),
                    "reason": "Keep aerobic volume ticking over with an easy spin.",
                    "basis": basis,
                    "figures": [],
                },
                {
                    "start": next_monday.isoformat(),
                    "reason": "Build with one steady tempo ride and one short VO2 max session.",
                    "basis": basis,
                    "figures": [],
                },
            ],
            "workouts": {"w1": _easy_workout(), "w2": _tempo_workout(), "w3": _vo2_workout()},
            "changes": [
                {"kind": "add", "date": today.isoformat(), "workout": "w1"},
                {"kind": "add", "date": next_monday.isoformat(), "workout": "w2"},
                {"kind": "add", "date": (next_monday + timedelta(days=3)).isoformat(), "workout": "w3"},
                {"kind": "move", "session_id": move_sid, "date": (next_monday + timedelta(days=2)).isoformat()},
                {"kind": "remove", "session_id": remove_sid},
            ],
            "own_sessions": [
                {
                    "session_id": move_sid,
                    "reason": "Shift your easy spin to Wednesday to keep a recovery day before Thursday's intervals.",
                }
            ],
        }
    )

    thread_id = _store.new_thread(athlete_id, "plan")
    msg_id = _store.add_message(
        athlete_id,
        thread_id,
        "coach",
        "chat",
        "Here is a two-week plan proposal. Review the added, moved and removed sessions below, then accept or decline.",
    )
    action_id = _plan_checks.store_plan_card(
        athlete_id,
        msg_id,
        "Two-week aerobic and VO2 build",
        "Balances easy riding this week with one tempo and one hard session next week.",
        coach_plan,
    )
    return thread_id, action_id


def seed_action(
    athlete_id: int, kind: str, proposal: dict, text: str = "Card.", thread_id: int | None = None
) -> tuple[int, int]:
    """Seed one coach message + action card for manual/test inspection (no API call)."""
    tid = thread_id if thread_id is not None else _store.new_thread(athlete_id, "general")
    mid = _store.add_message(athlete_id, tid, "coach", "chat", text)
    aid = _store.add_action(athlete_id, mid, kind, proposal)
    return tid, aid


def main() -> None:
    data_dir = _guard_data_dir()
    print(f"Touching test data folder: {data_dir}")
    print(f"Database: {platform.db_path()}")
    print("Athlete: 1")
    thread_id, action_id = seed(1)
    print(f"Seeded plan card #{action_id} in thread #{thread_id}.")
    print(f"Open /calendar or /coach?thread={thread_id} to view, accept, or decline.")


if __name__ == "__main__":
    main()
