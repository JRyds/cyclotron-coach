# Review: PR #27, M3 slice 1 (Calendar Accept engine, v2.2.2)

Reviewed by Claude (Opus), 16 Dec 2026, read-only. Branch `gemini/m3-slice1` at 844d268, base `claude/project-thread-rtr81y`.
Checked against `docs/gemini/task-m3-slice1.md` and `docs/drafts/m3-coach-month.md`.

## Verdict: sound. No fixes needed before merge.

## What I ran myself (fresh install from requirements-dev.txt)
- `ruff format --check .`: 304 files already formatted. `ruff check .`: all checks passed.
- `lint-imports`: 6 kept, 0 broken (calendar does not import coach or web).
- `pytest -q`: 385 passed (matches Gemini's report).
- GitHub checks on 844d268: `checks` success, `rules` (PR rules) success.
- Not run by me: Gemini's live app start (`/calendar` 200, `/settings` 2.2.2). No page changed, so taken from the report.

## Task points checked in the code
1. Whole plan or nothing: `accept` does the stale check, all checks and every write inside one `platform.connect()` block and does not catch errors. Test monkeypatches `_move_conn` to fail after a workout save and an add; counts of workouts, sessions and changes are unchanged afterwards.
2. Stale card: `latest_change_id > base_change_id` raises `Stale` before anything else, with the exact message. Tested after an outside `schedule` and on a second accept of the same card.
3. Protected sessions: past, matched, replaced and other athlete's sessions are refused; rider-placed sessions need a reason in `own_sessions`; a listed session that is not changed is refused. All tested, nothing written.
4. `coach_action_id`: must be a positive integer; set on every change row (tested for add, move, remove). Change rows are `source=coach`, `via=coach_card`; a moved rider session keeps `source=athlete`.
5. No behaviour change: `schedule`, `move`, `remove` keep signatures and now call the new connection-level helpers with the same values; the 17 existing calendar tests pass unchanged (test_sessions.py not edited).
6. Window: `window(today)` = today to Sunday of next week; tested Monday (14 days), Wednesday, Sunday.
7. File sizes: `_accept.py` 277, `test_accept_checks.py` 294, `test_accept.py` 236, `_sessions.py` 238, `api.py` 86. All under the caps (two files above 280, reported by Gemini as asked).
8. No migration, no new table, no AI call. Version 2.2.2 in both places.
9. PR template: all sections present; HANDOFF.md and TRACKER.md listed; test steps; one "Only JP can judge" item with why.

## Small notes (not blocking; for slice 4, no change now)
1. Refusal messages name session numbers and ISO dates ("Session 12 on 2026-12-18 ..."). When slice 4 shows them on the card, the workout name and day ("Thu 18 Dec") would read better. Recommend handling it in slice 4.
2. A badly formed plan passed as raw data returns Pydantic's own wording (for example "Field required"). Slice 3 builds the typed plan in coach, so the rider should never see these; worth one check in slice 3.
3. PR checklist ticks "Clicked through every changed page" although no page changed. Harmless here (true in spirit), noted only.

## Only JP can judge
1. Wording of the refusal messages (only visible once slice 4 adds the card). Current text:
   - "Your calendar changed since the coach wrote this. Ask the coach again."
   - "Your own session {id} on {date} needs a reason to be changed."
   - "Past session {id} on {date} cannot be changed."
   - "Session {id} is matched to a ride and cannot be changed."
   - "Session {id} is not a current session on this calendar."
   - "Added session on {date} is outside the plan window." / "Plan window cannot start before {date}." / "Plan window cannot end after {date}."
   Why only JP: tone and plainness of text he will read.
