# Build report: Onboarding backend — Slice 1a (`gemini/onboarding-backend`, v2.4.2)

## What was built
1. **Structured v2 profile schema & validation (`cyclotron/athletes/_profile_v2.py`):**
   - Steps 2–7 models (`week`, `other_sessions`, `away`, `goals_v2`, `injuries_v2`, `preferences`) with all agreed caps (6 other sessions, 5 away ranges ≤ 60 days, 3 goals, 5 current injuries, 500-char notes) and JP's locked Step 5 choices (`Gran fondo`, `Race`, `Brevet`, `Multi-day`, distance `1–10,000 km`, required `days` `2–30` for `Multi-day`, 4 power figures only, `Maintenance` mode; `Weight`, `Something else`, `Time trial`, `Other` rejected).
   - `compact_for_coach()` renders compact JSON omitting empty fields and dropped v1 sections (`background`, `current_training`, `kit`, `biomechanics`, `indoor_setup.power_source`), tested ≤ 1,200 tokens at all caps.
2. **Safe non-destructive v1 → v2 migration (`cyclotron/athletes/_profile_migrate.py`):**
   - `athletes.migrate_coach_profile(athlete_id)` converts a stored v1 profile into a new `schema_version = 2` row (`source = "migration"`), idempotent on repeat calls, leaving old versions untouched.
3. **Old-notes cutoff (`athletes.profile_start`, `coach/_package.py`, `coach/_store.py`, `coach/_view.py`):**
   - `profile_start` tracks the latest `onboarding`/`settings` save (no-op saves, coach-card saves, and migrations do not move it).
   - `_package._notes` skips notes and Q/A threads older than `profile_start`; open cards from before `profile_start` are automatically marked `superseded`; `coach.thread()` and `coach.chats()` expose `before_profile_start`.
4. **Start again backend (`coach/_restart.py`, `calendar/_sessions.py`, `trends/_breaks.py`, `athletes/_coach_profile.py`):**
   - `coach.start_again(athlete_id, today)` clears coach profile versions, coach threads/messages/cards/packages (nulling `coach_calls.package_id` while preserving `coach_calls` spending rows), future unmatched coach-planned Calendar sessions (from tomorrow onward), and future athlete-entered away breaks, scoped strictly to `athlete_id`.
   - Keeps rides, health, FTP/max HR/weight/CP, Step 1 profile, athlete's own Calendar sessions/notes/workouts, past breaks, and spending rows.

## Scope note
- Backend only (no UI pages changed); existing screens and all 461 existing tests remain green. Slice 1b will wire the 8-step Onboarding UI, Settings > What the coach knows, Start again screen, and old-chat banner.
