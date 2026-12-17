"""Start again and profile-start cutoff helpers for the coach module (onboarding.md §4 and §6)."""

from datetime import date, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _package, _store
from cyclotron.trends import api as trends


def supersede_old_cards(athlete_id: int) -> int:
    """Mark any open coach cards from before the athlete's profile_start as superseded."""
    cutoff = athletes.profile_start(athlete_id)
    return _store.supersede_before(athlete_id, cutoff) if cutoff else 0


def start_again(athlete_id: int, today: date | None = None) -> dict[str, int]:
    """Clear coaching state for one athlete while keeping rides, health, values, Step 1, own sessions and cost log.

    Clears:
    - All coach profile versions (steps 2-7).
    - All coach threads, messages, action cards, and saved packages (coach_calls rows stay for spending).
    - Future unmatched coach-planned Calendar sessions from tomorrow onward.
    - Future athlete-entered away breaks from today onward.
    """
    day = today or _package.today(athlete_id)
    profiles = athletes.clear_coach_profile(athlete_id)
    coach_cleared = _store.clear_for_restart(athlete_id)
    sessions = calendar.clear_future_coach_sessions(athlete_id, day + timedelta(days=1))
    away = trends.clear_future_away_breaks(athlete_id, day)
    return {"profiles": profiles, **coach_cleared, "coach_sessions": sessions, "away_breaks": away}
