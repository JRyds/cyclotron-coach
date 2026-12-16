# Report: Milestone 3, slice 1 — `calendar.accept` and `calendar.preview` (`gemini/m3-slice1`, v2.2.2)

Built by Gemini on branch `gemini/m3-slice1` from `origin/claude/project-thread-rtr81y` (`064f53f`, v2.2.1), following `docs/gemini/task-m3-slice1.md` and `docs/drafts/m3-coach-month.md` (sections 4, 5, and 9). Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. No AI call, no migration, no new table, no `coach`/`web` import, and no page changed.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice1.md` — working rules and slice 1 spec (sections A–F, 12 test cases, version 2.2.2, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 8, live state of drafts/reports/branches.
3. `docs/drafts/m3-coach-month.md` and `docs/drafts/m2-planned-sessions.md` — Milestone 3 source of truth (1–2 week ride-backed plans, atomic `calendar.accept`, stale-card check, protected sessions) and M2 session/change-log rules.
4. `cyclotron/calendar/api.py`, `_sessions.py`, `_changes.py`, `_workout_store.py`, `_check_steps.py`, `_view.py`, `migrations/0001_calendar.sql` — existing calendar interface, CRUD, `calendar_changes` (`via='coach_card'` and `coach_action_id` already present), workout store, and validation.
5. `cyclotron/calendar/tests/test_sessions.py` and `cyclotron/platform/_db.py` — test helpers and `connect()` transaction commit/rollback behaviour.
6. `.importlinter` and `tests/test_version.py` — 6 layering/interface contracts (`calendar` never imports `coach`) and version parity check.
7. `.github/pull_request_template.md` and `tools/pr_check.py` — required PR sections and automated PR rules check.

## 2. What was built (sections A to F)
- **A. Connection-level helpers refactor (`cyclotron/calendar/_sessions.py`, 238 lines, commit `92319d3`):**
  - Added `_schedule_conn(conn, athlete_id, workout_id, day, source, via, coach_action_id=None)` and `_move_conn(conn, athlete_id, session_id, day, session_source, log_source, via, coach_action_id=None)`.
  - Updated `_remove_conn` to accept `coach_action_id=None` and pass it through to `_changes.record`.
  - Kept public `schedule`, `move`, and `remove` signatures and behaviour unchanged (all 17 existing calendar tests pass unmodified).
- **B. Plan data model (`cyclotron/calendar/_accept_plan.py`, 108 lines, commit `904d79d`):**
  - Pydantic models with `extra="forbid"`: `AddChange` (`kind="add"`, `date`, exactly one of `workout` key or `library_id`), `MoveChange` (`kind="move"`, `session_id`, `date`), `RemoveChange` (`kind="remove"`, `session_id`), `OwnSession` (`session_id`, `reason` 1–200 chars), and `Plan`.
  - Enforces `MAX_CHANGES = 40` (technical limit), workout keys matching `^[A-Za-z0-9]{1,8}$`, no unused workout keys, no duplicate session ids across changes, and no duplicate ids in `own_sessions`.
- **C. Window and latest change id (`_accept_plan.py` + `cyclotron/calendar/_changes.py`, 66 lines, commit `904d79d`):**
  - Pure `window(today) -> (date, date)` from `today` to the Sunday of next ISO week (14 days inclusive on a Monday).
  - `latest_change_id(athlete_id) -> int` and connection-level `latest_change_id_conn(conn, athlete_id)` returning newest `calendar_changes.id` or `0`.
- **D & E. Preview and atomic Accept (`cyclotron/calendar/_accept.py`, 277 lines, commit `f76e4f8`):**
  - Exceptions `Stale` (exact message `"Your calendar changed since the coach wrote this. Ask the coach again."`) and `Refused` (`.problems` list, message joined by space).
  - Dataclasses `Preview`, `AddedPreview`, `MovedPreview`, `RemovedPreview` carrying dates, workout name, intent, `duration_text`, `Workout` object, plus `session_id`, `own_session`, and `reason` for moves/removals.
  - `preview(athlete_id, plan, today)` runs every check without writing anything and never raises for a bad plan.
  - `accept(athlete_id, plan, today, coach_action_id, base_change_id)` validates positive integer `coach_action_id`, checks `latest_change_id_conn > base_change_id` first (`Stale`), runs all shared checks (`Refused`), then saves each new workout once (`source="coach"`) and applies all changes in order inside one `platform.connect()` transaction (`via="coach_card"`, `coach_action_id` set; moved athlete sessions keep `source="athlete"` with log `source="coach"`). Any error rolls back the entire transaction.
- **F. Exports (`cyclotron/calendar/api.py`, 86 lines, commit `50cacab`):**
  - Exported `Plan`, `Preview`, `Stale`, `Refused`, `accept`, `preview`, `latest_change_id`, `window` with sorted `__all__`.
- **Version bump (`pyproject.toml`, `cyclotron/platform/api.py`, commit `7cf268c`):** bumped `2.2.1` → `2.2.2`.

## 3. Tests added (commit `bdfb39d`, 11 new test functions across 2 files)
- `cyclotron/calendar/tests/test_accept.py` (236 lines):
  1. Full plan apply (2 new workouts, 3 adds, 1 coach move, 1 coach remove, change-log fields and ordering).
  2. All-or-nothing rollback on mid-transaction failure (monkeypatched `_sessions._move_conn`).
  3. Stale refusal after external `calendar.schedule` and on a second `accept` of the same card.
  4. Test workout add (`intent="test_20min"`) scheduled as coach workout.
  5. `library_id` reuse without duplicating workouts; deleted/other-athlete/missing ids refused.
  6. Two-athlete isolation, `coach_action_id <= 0` refusal, >40 changes limit, and unused workout key refusal.
- `cyclotron/calendar/tests/test_accept_checks.py` (294 lines — reported below as >280 lines, under 300-line limit):
  1. Refusals for past, matched, replaced, and other-athlete sessions.
  2. Athlete-placed session protection: refused unlisted, unused listed id refused, accepted when listed (session stays `source="athlete"`, change log is `source="coach"`).
  3. `window()` on Monday (14 days), Wednesday, Sunday; refusals for window before today, after `window(today)[1]`, and change outside plan's own window.
  4. Invalid workouts (unknown intent, missing duration, non-ERG <3 min) refused with valid sibling workout not saved.
  5. `preview` returns identical problems to `accept` for every bad plan, writes 0 rows, and lists added/moved/removed with names and own-session reasons for a good plan.
- All 17 existing calendar tests in `cyclotron/calendar/tests/` continue to pass unchanged.

## 4. Commits on `gemini/m3-slice1`
1. `92319d3` — `Refactor calendar session helpers to accept a connection`
2. `904d79d` — `Add Plan data model, window helper, and latest_change_id`
3. `f76e4f8` — `Add atomic calendar.accept and read-only calendar.preview`
4. `50cacab` — `Export Plan, Preview, Stale, Refused, accept, preview, window, latest_change_id`
5. `bdfb39d` — `Add tests for calendar.accept, calendar.preview, and window`
6. `7cf268c` — `Bump version to 2.2.2 for Milestone 3 slice 1`
7. *(this commit)* — `Add m3-slice1 report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from the repo root:
- `ruff format .`: `303 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 258 files, 919 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `385 passed, 1 warning in 118.86s (0:01:58)`
- **Files above 280 lines (touched/added in this slice):** `cyclotron/calendar/tests/test_accept_checks.py` (294 lines; under the 300-line cap). All other touched/added files are <= 277 lines (`_accept.py` 277, `_sessions.py` 238, `test_accept.py` 236, `_accept_plan.py` 108, `api.py` 86, `_changes.py` 66).
- **App startup & `/calendar` check:** no page changed; started `uvicorn cyclotron.web.api:create_app --factory --port 8749` against an empty temporary `CYCLOTRON_DATA_DIR`, signed up, verified `/calendar` returned HTTP 200 and `/settings` displayed version `2.2.2`.

## 6. Differences from task file & what could not be checked
- **Differences:** None. `preview` and `accept` accept `Plan | dict` (so raw dicts with invalid workouts like unknown intent or missing duration return `Preview(problems=...)` / raise `Refused` identically to `Plan` instances). Technical limit `MAX_CHANGES = 40` is enforced on `Plan`.
- **Could not check:** No UI card or live coach call exists in this slice (those come in slices 3–5), so end-to-end Accept/Decline UX and real coach plan output are unchecked here.
