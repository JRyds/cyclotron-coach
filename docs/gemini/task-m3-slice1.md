# Task: Milestone 3, slice 1 — `calendar.accept` and `calendar.preview` (no AI, no page)

Name for this task: **m3-slice1**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and JP has said merge.

JP said yes on 16 Dec to starting the build of Milestone 3 with slice 1 and answered all four open questions of the
draft (Q1 to Q4: yes). This is **slice 1 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth;
read it whole, sections 4, 5 and 9 matter most). Build exactly what is below. Do not add, narrow or drop anything.
Anything else you think is missing: list it for JP with a recommendation, do not build it (rules.md items 8 and 10).

**What this slice is, in plain words:** the part of the Calendar that takes a proposed plan and applies it all at once
(Accept) or refuses it, plus a read-only preview of what it would do. It is the engine only. **No coach call, no
database table, no page, no button.** The Accept/Decline card JP sees on the Calendar comes in slice 4, and the coach
writing plans comes in slices 3 and 5. After this slice JP sees nothing new; it is checked by tests.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 8 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and `docs/drafts/m2-planned-sessions.md` (what a session, a move and a protected session are).
4. `cyclotron/calendar/api.py`, `_sessions.py`, `_changes.py`, `_workout_store.py`, `_check_steps.py`, `_view.py`, `migrations/0001_calendar.sql` (the `calendar_changes` table: `via` already allows `coach_card`, `coach_action_id` already exists).
5. `cyclotron/calendar/tests/test_sessions.py` (how tests build workouts and sessions) and `cyclotron/platform/_db.py` (`connect()` commits at the end of the block and rolls back on an error).
6. `.importlinter` (`calendar` must never import `coach`) and `tests/test_version.py`.
7. `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice1` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.1). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per
commit (suggested: 1 connection-level helpers refactor with no behaviour change, 2 plan model, 3 accept, 4 preview,
5 tests, 6 version, 7 report and docs).

## What to build (all in `cyclotron/calendar/`, only `api.py` is public)

### A. Refactor first, no behaviour change
`schedule` and `move` in `_sessions.py` each open their own connection, so they cannot be part of one transaction.
`remove` already has `_remove_conn(conn, ...)`. Add the same for the other two: `_schedule_conn(conn, athlete_id, workout_id, day, source, via, coach_action_id=None)` and `_move_conn(conn, athlete_id, session_id, day, session_source, log_source, via, coach_action_id=None)`, and make `schedule`, `move` and `_remove_conn` pass `coach_action_id` through to `_changes.record` (it already takes it). The public `schedule`, `move`, `remove` keep their signatures and results; all existing tests pass unchanged. `_move_conn` keeps two sources apart: the new session row's `source` (`session_source`) and the change log's `source` (`log_source`), because a coach card that moves a session the rider placed keeps that session as `athlete`'s but logs the change as `coach`. If `_sessions.py` would pass 300 lines, put the conn-level helpers in a new `_sessions_conn.py`.

### B. The plan data (`_accept_plan.py`, Pydantic, `extra="forbid"`)
Plain data, so `calendar` never imports `coach`. A `Plan` has:
- `window_from`, `window_to`: ISO dates.
- `workouts`: a dict from a short key (`A`, `B`, 1 to 8 letters or digits) to a `Workout` (the existing model). Each distinct new workout is written once.
- `changes`: a list, each one of:
  - `add`: `date`, and **either** `workout` (a key from `workouts`) **or** `library_id` (an existing library workout id of this athlete); exactly one of the two.
  - `move`: `session_id`, `date` (the new day).
  - `remove`: `session_id`.
- `own_sessions`: a list of `{session_id, reason}`: the sessions the rider placed (source `athlete`) that the card is allowed to move or remove. `reason` is 1 to 200 characters.
At most 40 changes in a plan (a technical limit; report it). A session id may appear in only one change. A workout key that no change uses is refused. A test is just an `add` of a workout whose intent is one of the six tests; no special code.

### C. `window(today) -> (date, date)` and `latest_change_id(athlete_id) -> int`
- `window(today)`: from `today` to the **Sunday of next week** (ISO weeks, Monday first). Mid-week that is up to 14 days; on a Monday it is 14 days. Pure function, in `_accept_plan.py`.
- `latest_change_id(athlete_id)`: the newest `calendar_changes.id` for the athlete, or 0 if none.

### D. `preview(athlete_id, plan, today) -> Preview` (read-only, writes nothing)
Runs **every check of `accept` below** and returns a `Preview` dataclass: `problems: list[str]` (plain sentences, empty when fine), and when fine three lists `added`, `moved`, `removed`, each entry with the date(s), workout name, intent, planned duration text (`duration_text`) and the `Workout` itself (so slice 4 can draw M2's step chart); a moved or removed entry also carries the session id and whether it is one of the rider's own sessions with its reason. It never raises for a bad plan; it returns the problems.

### E. `accept(athlete_id, plan, today, coach_action_id, base_change_id) -> list[int]`
Applies the **whole plan in one `platform.connect()` block, or nothing**. Returns the ids of the sessions it created. Order:
1. **Stale check first:** if `latest_change_id(athlete_id) > base_change_id`, raise `Stale` with the message: `Your calendar changed since the coach wrote this. Ask the coach again.` `Stale` is a class in `calendar` (subclass of `Exception`), exported from `api.py`, so slice 4 can close the card as superseded.
2. **All other checks** (same code as `preview`); any problem raises `Refused` (exported; its message is the problems joined with a space; also keep the list as `.problems`). The checks:
   - the window starts on or after `today` and ends on or before `window(today)[1]`;
   - every date a change touches (an add's day, a move's old and new day, a remove's day) lies inside the plan's window and is not before `today`;
   - **past sessions** (before `today`) and **matched sessions** (a row in `calendar_matches`) are never moved or removed;
   - a session that is not a current session of this athlete (wrong id, already replaced, other athlete) is refused;
   - a session with source `athlete` can be moved or removed only if it is listed in `own_sessions` with a reason; a listed id that the plan does not move or remove is refused (so the list shows only what changes);
   - every workout passes `check_workout` (use the same ERG setting lookup as `save_workout`: `athletes.settings_on(athlete_id, today).get("erg")`); the problems are put in the message in plain words;
   - a `library_id` must be a non-deleted workout of this athlete.
3. **Apply** inside the one transaction, using the conn-level helpers from A and `_workout_store.save(conn, athlete_id, workout, None, "coach")` once per key (the new workouts are saved with source `coach`), then each change in the order given. Every `calendar_changes` row carries `source = coach`, `via = coach_card`, and `coach_action_id` set. A move of an `athlete` session keeps the new session row's source `athlete`. An add creates a session with source `coach`.
4. Any exception during step 3 rolls everything back (`platform.connect()` does this). Do not catch and swallow.
`coach_action_id` must be a positive integer (it points at a table `calendar` must not reference: no foreign key, no import).
A second `accept` of the same card is refused by the stale check, because the first one moved the change id. Write a test for that; do not add a "used" flag.

### F. Exports
`api.py` (at most 150 lines) adds: `Plan`, `Preview`, `Stale`, `Refused`, `accept`, `preview`, `latest_change_id`, `window`, and keeps `__all__` sorted as it is now. No other module needs a change. Any file above 300 lines fails the size test; split instead.

## Tests (`cyclotron/calendar/tests/test_accept.py`; split into two files if it passes 280 lines)
Use the same style as `test_sessions.py`. Each test below is required:
1. A plan with two new workouts, three adds, one move of a coach session and one remove of a coach session is applied; sessions and change rows are exactly as expected (`source` coach, `via` `coach_card`, `coach_action_id` set, `base` ordering by id).
2. **All or nothing:** make the last change fail inside the transaction (for example monkeypatch `_move_conn` to raise on the third call); afterwards no new workout, no session and no change row exists, and the earlier sessions are untouched.
3. **Stale:** write a change after `base_change_id` (for example `calendar.schedule`); `accept` raises `Stale` with the exact message and writes nothing. A second `accept` of the same plan after a good first one raises `Stale`.
4. Past session, matched session, replaced session, other athlete's session: each is refused and nothing is written.
5. A session placed by the rider: refused when not listed; accepted when listed with a reason (the moved session's source stays `athlete`, the change row's source is `coach`); a listed id that is not changed is refused.
6. Outside the window (before today, after `window(today)[1]`, change date outside the plan's own window): refused. Check `window` on a Monday (14 days), on a Wednesday and on a Sunday.
7. An invalid workout (for example an unknown intent or a step with no duration): refused, nothing written; a valid one next to it is not saved either.
8. A test add (intent a test, with a date) puts the test on the calendar as a coach workout.
9. `library_id` of an existing workout schedules it without making a new workout; a deleted or other athlete's workout is refused.
10. `preview` returns the same problems as `accept` for each bad plan above, never writes a row (count rows before and after), and for a good plan lists added, moved and removed with names and the athlete-own reasons.
11. Two athletes: accepting for athlete 1 does not change athlete 2's calendar or change ids.
12. The existing calendar tests still pass unchanged (the refactor of A).
Add no test of coach wording: there is no coach in this slice.

## Checks, counts and limits
- Run from the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- **Size:** 300 lines per file (150 for `api.py`); the size test covers tests and markdown too. Report any file above 280.
- **Version:** bump the patch version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.1` to **`2.2.2`**; `tests/test_version.py` fails if they differ. (No page changes, so this is a patch.)
- **No page changes:** no click-through is needed; write "no page changed" in the PR and report. The app must still start and `/calendar` still open: run it once as in rules.md item 16 and say so.
- No migration, no new table, no import of `coach` or `web`, no AI call. If you think one is needed, **stop and write why in the report** (HANDOFF section 6).
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Slice 2 (coach tables, card status), slice 3 (typed plan in `coach/`, window and basis checks), slice 4 (card in `web`),
slice 5 (switch on), slice 6 (Plan ahead button). The "basis ride and figure per week" rule lives in slice 3, not here.
Closing a card as superseded is slice 2: here `accept` only raises `Stale`.

## Handover
1. Report to `docs/reports/m3-slice1.md`: files read, what was built per section A to F with the files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says slice 1 built); tick queue item 8 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code (for example: run `pytest cyclotron/calendar/tests/test_accept.py -q` and expect all to pass; open `/calendar` and expect it unchanged), all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: the plain wording of the two refusal messages (stale calendar, refused plan); nothing else is visible in this slice.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice1.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
