# Report: Progress page (`gemini/progress-page`, v2.2.0)

Built by Gemini on branch `gemini/progress-page` from `origin/claude/project-thread-rtr81y` (`1e09de0`, v2.1.1), following `docs/gemini/task-progress-page.md` and `docs/drafts/progress-page.md` (PR #17, `e6b260b`). Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-progress-page.md` — working rules and task brief (Items 0–4, branch, mockup-first CSS block, version 2.2.0, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branching/commit rules, queue item 6, live states of drafts/reports/branches.
3. `docs/drafts/progress-page.md` — full Progress page spec (Sections A–E, JP's 16 Dec decisions, mockup-first CSS, no new tables, no older Garmin bests table/form).
4. `docs/reports/progress-and-activity-mockups.md` — origin and 12 Dec review of the Progress mockup.
5. `docs/drafts/mockups/progress.html` and `docs/drafts/mockups/mockups.css` (from `origin/gemini/progress-mockup`, `5711341`) — markup and the 6 Progress CSS classes.
6. `docs/reports/real-ride-check.md` (lines 12, 76–88, 102, 173) — 4-of-20 real-ride evidence for 15 kJ/kg durability step.
7. `.github/pull_request_template.md` and `tools/pr_check.py` — PR rules enforced in CI.
8. Code & docs: `cyclotron/science/_metrics.py`, `cyclotron/science/api.py`, `cyclotron/science/tests/test_metrics.py`, `cyclotron/analysis/_process.py`, `cyclotron/analysis/api.py`, `cyclotron/web/_history.py`, `cyclotron/web/_history_guides.py`, `cyclotron/web/_chart.py`, `cyclotron/web/_profile.py`, `cyclotron/web/_rider.py`, `cyclotron/web/_sections.py`, `cyclotron/web/_app.py`, `cyclotron/web/_calendar.py`, `cyclotron/web/templates/base.html`, `cyclotron/web/templates/settings/rider.html`, `cyclotron/web/templates/settings/profile.html`, `cyclotron/web/templates/_history_body.html`, `cyclotron/web/templates/_history_pop.html`, `cyclotron/web/templates/history.html`, `cyclotron/web/static/style.css`, `cyclotron/trends/_days.py`, `cyclotron/trends/_progress.py`, `cyclotron/trends/_aerobic.py`, `cyclotron/trends/_store.py`, `cyclotron/trends/api.py`, `cyclotron/athletes/_profile_clean.py`, `cyclotron/athletes/_profile_models.py`, `cyclotron/athletes/_coach_profile.py`, `cyclotron/athletes/api.py`, `cyclotron/coach/methods.md`, `cyclotron/coach/house.md`, `cyclotron/coach/_schema.py`, `cyclotron/coach/_checks.py`, `cyclotron/coach/_parts.py`, `cyclotron/calendar/api.py`, `cyclotron/calendar/_view.py`, `cyclotron/calendar/_matching.py`, `cyclotron/dataprofile/api.py`, `cyclotron/dataprofile/_parts.py`, `cyclotron/dataprofile/_more.py`, `cyclotron/dataprofile/_rides.py`, `cyclotron/sync/_work.py`, `.importlinter`, `pyproject.toml`, `cyclotron/platform/api.py`, `docs/d2/sports-science-reference.md`, `docs/d2/v1-rules-carried.md`, `docs/d2/coaching-methods.md`, `docs/d3/traceability.md`, `docs/d3/technical-design.md`, `docs/d4/screens.md`, and v1 `CycloTron/app/templates/card.html` and `_card_coach_data.html`.

## 2. Items completed
1. **Mockup copy (done, `230fd39`):** copied `docs/drafts/mockups/progress.html` and `mockups.css` from `origin/gemini/progress-mockup` into the build branch for side-by-side review (not served or imported).
2. **Item 0 — Durability step 15 kJ/kg (done, `2e47349`):**
   - `cyclotron/science/_metrics.py`: `DURABILITY_KJ_PER_KG = [10, 15, 20, 30, 40]` (no 5 kJ/kg) and exported `DURABILITY_KJ_PER_KG` in `cyclotron/science/api.py`.
   - `cyclotron/analysis/_process.py`: bumped `PROCESSING_VERSION` from `6` to `7` (JP confirmed "2 yes") so `analysis.catch_up` re-processes stored rides on the next sync.
   - Updated `docs/d2/sports-science-reference.md` §8 (line 173), `docs/d2/v1-rules-carried.md` (line 742 comment), `cyclotron/coach/methods.md` (line 80) and `docs/d2/coaching-methods.md` (line 86). `docs/d3/traceability.md` line 434 lists only the constant name, not its values.
   - Updated `cyclotron/science/tests/test_metrics.py` (`{10, 15, 20}` + dedicated `test_durability_15_kj_per_kg_step`) and recorded the intentional v1 delta in `tests/test_annex_constants.py`.
3. **Item 1 — Goal figure histories and `target_value` (done, `12e47bf`):**
   - Added `target_value: int | float | None` (accepting any positive number; range **unknown**) and `MEASURE_UNITS` in `cyclotron/athletes/_profile_clean.py`, `cyclotron/athletes/_profile_models.py`, and `cyclotron/athletes/api.py`.
   - Added one plain sentence to `cyclotron/coach/methods.md` (and `docs/d2/coaching-methods.md`) instructing the coach to include `target_value` alongside text `target` on figure goals; added optional numeric `Target number` field in `cyclotron/web/_profile.py` and `settings/profile.html` so saving Settings preserves `target_value`.
   - Added `trends.best_effort_series()` and `trends.watts_at_z2_summary()` in `cyclotron/trends/_progress.py` and `trends/api.py`.
   - Added `/history/watts_at_z2`, `/history/best_5min`, `/history/best_20min` in `cyclotron/web/_history.py` (with no invented guide wording in `_history_guides.py`) and horizontal `.ln-goal` target line support in `cyclotron/web/_chart.py` and `_history_body.html`.
   - Tests in `cyclotron/web/tests/test_goal_histories.py` and `cyclotron/coach/tests/test_profile_goal_target.py`.
4. **Item 2 — `calendar.consistency()` (done, `3c53bd8`):**
   - Added `cyclotron/calendar/_consistency.py` and exported `consistency(athlete_id, today)` in `cyclotron/calendar/api.py`: counts the last 4 full Monday–Sunday weeks (excluding current partial week), matched rides only (`Session.activity_id`), no break-week logic, and returns `has_plan: False` with 4-week riding fallback (`rides`, `seconds`, `active_weeks`) from `activities.list` when no sessions are planned.
   - Tests in `cyclotron/calendar/tests/test_consistency.py`.
5. **Item 3 — Recent wins in `dataprofile`, kept away from the coach (done, `550992e`):**
   - Added `cyclotron/dataprofile/_wins.py` (stored under `"wins"` in `dataprofile_days.profile_json`; no new table): covers the 21 power durations (`BEST_EFFORT_SECONDS`, all-time and 90-day), best steady Z2 block EF ("of this ride", with block `temperature_c`), steady-ride decoupling < 5% (≥ 20 min), durability after `DURABILITY_KJ_PER_KG` (including 15 kJ/kg), longest ride (time, distance), and most climbing; first-import noise control (must beat an earlier stored ride); grouped into one row per ride; hidden rides excluded.
   - Stripped `"wins"` in `cyclotron/coach/_parts.py:profile()` (`data.pop("wins", None)`) via `dataprofile.api` only so the coach package is byte-for-byte identical.
   - Tests in `cyclotron/dataprofile/tests/test_wins.py` and `cyclotron/coach/tests/test_package_no_wins.py`.
6. **Item 4 — `/progress` page, menu item, and Settings redirect (done, `10ef817`):**
   - Added `cyclotron/web/_progress.py` (238 lines) and templates `progress.html`, `_progress_goals.html`, `_progress_wins.html`, `_progress_rider.html`, registered in `cyclotron/web/_app.py`.
   - Menu in `base.html`: `Home, Activities, Calendar, Progress, Coach, Settings`.
   - `/settings/rider` redirects to `/progress#rider-data`; removed `"What your rides show"` row from `cyclotron/web/_sections.py`.
   - Checked `docs/d4/screens.md:29` and `docs/d3/technical-design.md:498`: both were already updated in PR #17 to state records are on Progress only.
   - Appended the 6 mockup classes as one isolated block `/* Progress page styles (from the mockup) */` in `cyclotron/web/static/style.css`.
   - Tests in `cyclotron/web/tests/test_progress_page.py`.
7. **Version bump (done, `7d15c01`):** bumped `2.1.1` → `2.2.0` in `pyproject.toml` and `cyclotron/platform/api.py` (minor release for a new page, matching `2.1.0` for M2).

## 3. Choices, grep findings, and open items
1. **Item 0 grep & old-bundle re-processing:** Grepped `DURABILITY_KJ_PER_KG|kj_per_kg|kJ/kg` across `cyclotron/`: `science/_metrics.py` (computation), `analysis/_cycling.py` and `_store.py` (generic storage of whatever steps `science.durability` returns), `trends/_progress.py:13` (`DURABILITY_STEP = "10"`, unchanged for the 10 kJ/kg Home/history series), `web/_ride_tables.py:208` (renders all stored steps dynamically), `web/templates/home.html:77` and `_history.py:78` / `_history_guides.py:62-63` (10 kJ/kg series), `coach/methods.md:80` (updated to include 15). Bumping `PROCESSING_VERSION` to `7` causes `sync/_work.py:27` (`analysis.catch_up`) to re-process stored rides on the next sync.
2. **Item 1 `watts_at_z2` baseline rule (`cyclotron/trends/_aerobic.py:85-97`):**
   - `BASELINE_DAYS = 42` (6 complete weeks) and `BASELINE_MIN_RIDES = 5`.
   - `end = start + timedelta(days=BASELINE_DAYS - 1)`; returns `None` if `day < end` or `len(rides) < 5`.
   - `whr_end = whr_since + timedelta(days=BASELINE_DAYS - 1)`; `whr` is only computed when `set_hr and day >= whr_end`.
   - Percentage shown is watts-only (`round((whr / base.whr - 1) * 100, 1)`), never the fitness line, and omitted before baseline exists.
3. **Item 1 `target_value` shape & open guide wording:** Accepted any positive `int | float` (range **unknown**); non-positive or non-numeric values clean to `None`; unit comes from `athletes.MEASURE_UNITS`. **Open item for JP:** `_history_guides.py` has no guide text for `watts_at_z2`, `best_5min`, or `best_20min`, so their pop-outs render without a guide until JP supplies/approves wording.
4. **Item 3 coach stripping & layout choices:** `"wins"` is stored in `dataprofile_days.profile_json` and popped in `cyclotron/coach/_parts.py:profile()` through `dataprofile.api` only. The 90-day window (`WINS_WINDOW_DAYS = 90`) and 8-row cap (`WINS_VISIBLE = 8`, older rows in `<details>`) are layout choices with **no source**.
5. **Item 4 `durability_latest`:** `trends.durability_series()` filters `DURABILITY_STEP = "10"` and returns `{date, min20, min5}` with no step field. On JP's yes ("1 yes"), `_progress_rider.html` displays `durability_latest` as `after 10 kJ/kg` (20-min if present, else 5-min, plus date) without changing `dataprofile`'s coach-read shape.

## 4. Commits on `gemini/progress-page`
1. `230fd39` — `docs: copy Progress mockup into build branch for review`
2. `2e47349` — `science: add 15 kJ/kg durability step and bump PROCESSING_VERSION to 7`
3. `12e47bf` — `goals: add target_value and watts_at_z2, best_5min, best_20min histories with target line`
4. `3c53bd8` — `calendar: add consistency() over last 4 full Monday-to-Sunday weeks with riding fallback`
5. `550992e` — `dataprofile: compute Recent wins and strip from coach package`
6. `10ef817` — `web: build /progress page, add menu item, redirect /settings/rider`
7. `731adb0` — `tests: use dated FIT fixtures and record 15 kJ/kg annex delta and guide exclusions`
8. `7d15c01` — `release: bump version to 2.2.0 for Progress page`
9. *(this commit)* — `docs: add progress-page report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from repo root:
- `ruff format .`: `286 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 255 files, 897 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `368 passed, 1 warning in 106.88s (0:01:46)`
- Files above 280 lines (none touched here; all <= 300): `cyclotron/science/_ride_parts.py` (298), `cyclotron/web/_workout_form.py` (295), `cyclotron/science/_sections.py` (294), `cyclotron/web/tests/test_calendar_plan.py` (289), `cyclotron/web/tests/test_activity_extras.py` (285), `tools/traceability.py` (282). Largest new file: `cyclotron/web/_progress.py` (238 lines).

## 6. Local laptop & phone click-through
Tested against an isolated empty `CYCLOTRON_DATA_DIR` on `http://127.0.0.1:8744/` at `1280x850` (laptop) and `390x844` (phone):
- Signed up `testrider`, verified `/setup`, completed onboarding in the isolated temp DB (since `/setup` requires a live Garmin Personal API key), opened `/progress` with no data: verified empty goals state, `Edit goals` → `/coach`, `4-week riding` fallback, menu order `Home, Activities, Calendar, Progress, Coach, Settings`, `/settings/rider` → `/progress#rider-data` redirect, and `"What your rides show"` removed from `/settings`.
- Seeded fictional rides, walk, 3 goals (with numeric `target_value`), and 1 matched + 1 unmatched planned session: verified all 5 sections at `1280x850`, opened `"Best 20-minute power"` pop-out with dotted `Goal target (250 W)` line, toggled Power records `Table | Curve`, verified `"More from what the coach reads"` `<details>` open on laptop and closed on `390x844` phone with zero horizontal overflow and zero console errors.
- Compared side by side with `docs/drafts/mockups/progress.html` and v1 `CycloTron/app/templates/card.html` + `_card_coach_data.html`.

## 7. Differences from task file & what could not be checked
- **Differences:** None beyond JP's two Step 0 confirmations (`1 yes`: display `durability_latest` at `10 kJ/kg` as stored; `2 yes`: bump `PROCESSING_VERSION` to `7`).
- **Could not check:** Real Garmin sync / real rides on JP's server, live Anthropic coach proposing a goal with `target_value`, and how the mockup styles + Recent wins + YTD wording feel on JP's real history.
