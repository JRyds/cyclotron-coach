# Report: Milestone 3, slice 4 — plan card in `web`, Accept and Decline (`gemini/m3-slice4`, v2.2.5)

Built by Gemini on branch `gemini/m3-slice4` from `origin/claude/project-thread-rtr81y` (`69c5806`, v2.2.4), following `docs/gemini/task-m3-slice4.md` and `docs/drafts/m3-coach-month.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. **No Anthropic API key was used and no real coach call was made**; every coach and web test uses seeded cards or the fake client of `cyclotron/coach/tests/test_coach.py`.

**Above-threshold hard-ride rule note (section E.1):** The 60-second, 105% line (`vo2max` or `anaerobic` effort from `science.efforts`, or >= 60 s HR `bands.above_s` when no power/FTP exists) is our own rule, built from the app's effort finder, not a published one. No published minimum exists. Only the count of about two hard sessions a week is sourced (Stöggl and Sperlich 2015).

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice4.md` — working rules and slice 4 spec (sections E, A–D, tests, v2.2.5, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 10 ticked (slice 3 merged in PR #29), queue item 11, Later items, live state.
3. `docs/drafts/m3-coach-month.md`, `docs/reports/m3-slice1.md`, `m3-slice2.md`, `m3-slice3.md` — M3 source of truth and slice 1–3 build reports.
4. `cyclotron/calendar/api.py`, `_accept.py`, `cyclotron/coach/_plan.py`, `_plan_checks.py`, `_plan_part.py`, `cyclotron/science/_ride_parts.py`, `cyclotron/science/api.py` — calendar `Plan`/`preview`/`accept`/`Stale`/`Refused`, stored proposal shape, effort finder (`EFFORT_MIN_S = 60`).
5. `cyclotron/coach/_chat.py`, `_store.py`, `_view.py`, `_checks.py`, `_flow.py`, `api.py`, `cyclotron/web/_activity.py`, `_coach_chat.py`, `_calendar.py`, `_calendar_view.py`, `_workout_chart.py`, `web/templates/_cards.html`, `_thread.html`, `_step_chart.html`, `calendar.html`, `workout.html`, `coach.html`, `web/static/style.css` — card decision flow, thread/calendar views, step chart partial.
6. v1 final (`CycloTron` `origin/main`, v1.1.1): `app/templates/calendar.html`, `workout.html`, `_step_chart.html`, `app/static/style.css` — panel, button-row, calendar bar/filter, step chart, and palette tokens.
7. `cyclotron/web/tests/conftest.py`, `test_calendar_plan.py`, `docs/d4/screens.md` — signed-in web test helpers and D4 action-card rules.
8. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py` — 6 architecture contracts, version parity test, and PR checklist enforcement.

## 2. What was built (sections E, A to D)
- **E.1 Hard-ride count (`cyclotron/coach/_plan_part.py`, 92 lines; `cyclotron/science/api.py`, 122 lines; `docs/TRACKER.md`; commit `ce785ca`):**
  - Exported `EFFORT_MIN_S` (60 s) from `cyclotron/science/api.py`.
  - `_above_threshold_count` now counts power + FTP rides only when `bundle["cycling"]["efforts"]` has a `vo2max` or `anaerobic` effort (sprints excluded), and rides without power/FTP only when HR `bands["above_s"] >= 60` s; returns `None` when no ride this week has either figure, `0` when no rides exist. Documented our own 60 s / 105% rule in the code comment and updated `docs/TRACKER.md`.
- **E.2 One-step plan card storage (`cyclotron/coach/_plan_checks.py`, 98 lines; `cyclotron/coach/_store.py`, 189 lines; commit `bc12a45`):**
  - Added optional `conn=` parameter to `_store.add_action` and `_store.supersede_open`; `store_plan_card` now inserts the new card and supersedes older open plan cards inside one `platform.connect()` transaction so a failure rolls back both.
- **A. `coach.decide` for plan and dated test cards (`cyclotron/coach/_chat.py`, 88 lines; `_checks.py`, 151 lines; `_flow.py`, 150 lines; commit `c5c3b3c`):**
  - `plan` Accept calls `calendar.accept(athlete_id, plan, today, action_id, base_change_id)` (today in athlete's time zone) and marks the card `accepted`; `calendar.Stale` or `calendar.Refused` marks the card `superseded` and raises `CoachError` with the plain message; `plan` Decline marks `declined`.
  - `test` card with optional `date` + `workout` validates via `calendar.preview` in `_checks.action` and schedules a one-add coach workout on Accept; undated `test` cards behave as before.
- **B & C. Plan card UI, `coach.open_plan`, and Calendar band (`cyclotron/coach/_view.py`, 112 lines; `coach/api.py`, 41 lines; `cyclotron/web/_plan_card.py`, 185 lines; `_plan_card.html`, 71 lines; `_cards.html`, 20 lines; `calendar.html`, 148 lines; `_calendar.py`, 201 lines; `_activity.py`, 203 lines; `_coach_chat.py`, 25 lines; `style.css`; commits `a76e22d`, `2e06e5d`, `0e6eb06`):**
  - Added `coach.open_plan(athlete_id)` returning the open plan card with its message, and included `"plan"` threads in `coach.chats(athlete_id)`.
  - `_plan_card.py` builds read-only `calendar.preview` lists (Added, Moved or changed, Removed), week basis lines (`Week of <date>: <reason>. Because of <ride name (date) | your typical week of the last six weeks>.`), step charts via `_step_chart.html` in today's watts/bpm, own-session tags + reasons, and status/stale/unapplicable notices (no buttons on stale/superseded; no Accept when preview reports problems).
  - Shown in Coach chat under the coach's message and in a `"The coach proposed a plan"` band above the month on `/calendar`. `/cards/{action_id}` catches `CoachError` to flash stale/refused messages and flashes `"Plan accepted: N sessions added."` on plan Accept.
  - Styles use only existing v1 palette tokens (no new colours); middle x-axis ticks hide inside `.plan-card` below `36em` so phone charts have no tick overlap.
- **D. Dev seed script (`tools/seed_plan_card.py`, 222 lines; commits `9870f29`, `c6fb5d6`):**
  - Run only by hand against a test copy: `CYCLOTRON_DATA_DIR=<temp folder> python tools/seed_plan_card.py`.
  - Refuses unless `CYCLOTRON_DATA_DIR` is set and is not a server/production folder, prints the folder/DB/athlete it touches, and seeds one valid two-week plan card (3 adds, 1 athlete-placed move with reason, 1 coach remove) for athlete 1 with no API call.
- **Version bump (`pyproject.toml`, `cyclotron/platform/api.py`, commit `1548105`):** bumped `2.2.4` → `2.2.5`.

## 3. Tests added (seeded cards & fake client; no real coach call)
- `cyclotron/coach/tests/test_plan_slice4.py` (216 lines): E1 hard-ride count (2-hour easy ride with 1 s spike → `0`, 3×3 min at 110% → `1`, sprints → `0`, power-less HR 90 s → `1` / 20 s → `0`, missing → `None`); E2 atomic `store_plan_card` rollback on supersede failure; A plan Accept/Decline/Stale/Refused, crash-after-accept stale guard, two-athlete isolation, and dated/undated `test` cards + `_checks.action`.
- `cyclotron/web/tests/test_plan_card.py` (230 lines): Calendar band presence/absence, Added/Moved/Removed lists + step charts + own-session reason, Accept from Calendar (flash + sessions + `coach_card` change rows + second Accept no-op), Decline, Stale, unapplicable card (no Accept button), dated/undated test cards via `/cards/<id>`, and two-athlete isolation.

## 4. Commits on `gemini/m3-slice4`
1. `ce785ca` — `Count Above threshold rides only for real hard efforts (M3 slice 4 E1)`
2. `bc12a45` — `Store new plan card and supersede older ones in one transaction (M3 slice 4 E2)`
3. `c5c3b3c` — `Handle plan cards and dated test cards in coach.decide and _checks (M3 slice 4 A)`
4. `a76e22d` — `Add coach.open_plan and include plan threads in coach.chats`
5. `2e06e5d` — `Render plan cards in Coach chat and Calendar band with Accept and Decline (M3 slice 4 B-C)`
6. `9870f29` — `Add dev-only tools/seed_plan_card.py for manual plan card preview (M3 slice 4 D)`
7. `e81a2db` — `Add web end-to-end tests for plan cards, Calendar band, stale handling, and test cards`
8. `1548105` — `Bump version to 2.2.5 for Milestone 3 slice 4`
9. `33f73b7` — `Keep web plan card tests on public module api.py imports`
10. `c6fb5d6` — `Keep web plan card tests free of coach table names`
11. `0e6eb06` — `Avoid phone step-chart tick overlap and raw session IDs on closed plan cards`
12. *(this commit)* — `Add m3-slice4 report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from the repo root:
- `ruff format .`: `316 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 268 files, 1013 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `409 passed, 1 warning in 116.55s (0:01:56)` (plus `9 passed` on `test_plan_card.py`, `test_tables.py`, `test_version.py` after final polish commit `0e6eb06`).
- **Files above 280 lines:** none among Python, template, test, tool, or markdown files touched/added (largest is `cyclotron/web/tests/test_plan_card.py` at 230 lines; `tools/seed_plan_card.py` 222; `test_plan_slice4.py` 216; `_activity.py` 203; `_calendar.py` 201). Pre-existing `cyclotron/web/static/style.css` is 1,317 lines.
- **Browser click-through (laptop 1280×800 and phone 390×844, seeded via `tools/seed_plan_card.py`, zero console errors, zero error pages):**
  - Laptop `/calendar`: `"The coach proposed a plan"` band sits above the month grid with week-basis lines, Added (3 interactive step charts; hovering a bar showed `"Bike 10:00–40:00 / 30:00 / Custom Power 60-70% FTP (150-175 W)"`), Moved or changed (`your own session` + reason), Removed, and Accept/Decline buttons.
  - Laptop `/coach?thread=1`: Same card rendered inside the coach message bubble with zero horizontal overflow.
  - Phone `/calendar` and `/coach?thread=1`: Clean vertical stacking and zero horizontal overflow; caught x-axis middle-tick overlap on narrow charts (`40:00`/`45:00`) and raw `Session #1` fallback on accepted cards, both fixed in `0e6eb06`.
  - Clicking Accept on `/calendar`: Redirected to `/calendar` with `"Plan accepted: 3 sessions added."`, band vanished, 3 new sessions + moved session appeared on the month grid, removed session cleared, and `/coach?thread=1` showed `Accepted` with no buttons.

## 6. Differences from task file & what could not be checked
- **Differences:** None. `coach.chats` also includes `"plan"` threads so seeded (and future slice 6) plan conversations appear in Coach chat.
- **Could not check:** No real Anthropic API key or live coach call was used (plan cards stay switched off until slice 5), and Garmin key validation on `/setup` could not be run without JP's real key (test athlete was marked onboarded in the temp DB).
