# Report: Milestone 2 fixes (`gemini/m2-fixes`, v2.1.1)

Built by Gemini on branch `gemini/m2-fixes` from `origin/claude/project-thread-rtr81y` (`c014d3a`, v2.1.0), following `docs/gemini/task-m2-fixes.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged.

## 1. Files read
1. `docs/gemini/rules.md` — Gemini working rules (short replies, sourced facts, JP yes for visible/scope changes, v1 layout, 300/150-line limits, checks, laptop+phone click-through, `Co-Authored-By`).
2. `docs/gemini/task-m2-fixes.md` — Task brief for the three agreed M2 fixes and version bump (`2.1.0` -> `2.1.1`).
3. `docs/HANDOFF.md` — Roles, milestones, branching/commit rules, section 5 queue item 5.
4. `docs/TRACKER.md` — Status of drafts, reports, queue items, and branches.
5. `docs/reports/m2-planned-sessions.md` — M2 build report (section 5 items 1 and 4).
6. `docs/reviews/m2-build-review-16-dec.md` — Claude's M2 review (Problems 1 and 2, Next build).
7. `docs/drafts/m2-planned-sessions.md` — Sections 8–14 (decisions 2 and 3, tables, `calendar/api.py`, file limits).
8. Code & tests: `cyclotron/calendar/_matching.py`, `cyclotron/calendar/_sessions.py`, `cyclotron/calendar/migrations/0001_calendar.sql`, `cyclotron/calendar/api.py`, `cyclotron/web/_calendar_sessions.py`, `cyclotron/sync/_work.py`, `.importlinter`, `cyclotron/web/templates/setup.html`, `cyclotron/web/templates/_form.html`, `cyclotron/web/_setup.py`, `cyclotron/athletes/_values.py`, `cyclotron/athletes/_profile.py`, `cyclotron/athletes/api.py`, `cyclotron/trends/_history.py`, `cyclotron/web/_history.py`, `tests/test_tables.py`, `tests/test_version.py`, `pyproject.toml`, `cyclotron/platform/api.py`, `cyclotron/calendar/tests/test_matching.py`, `cyclotron/sync/tests/test_sync.py`, `cyclotron/web/tests/test_calendar_plan.py`, `cyclotron/web/tests/test_pages.py`, `cyclotron/web/tests/conftest.py`.
9. v1 weight limit sources: `CycloTron/app/routes/settings.py:209-214`, `CycloTron/app/migrations/0002_new_data_model.py:109`.
10. `.github/pull_request_template.md` and `tools/pr_check.py`.

## 2. Items completed
1. **Item 1 — Unmatch must stick (done):**
   - Added `cyclotron/calendar/migrations/0002_unmatched.sql` with `STRICT` table `calendar_unmatched (athlete_id INTEGER NOT NULL, activity_id INTEGER NOT NULL, unmatched_utc TEXT NOT NULL CHECK (...), PRIMARY KEY (athlete_id, activity_id))`.
   - Updated `cyclotron/calendar/_matching.py`: `unmatch()` records `(athlete_id, activity_id, utc_now)` in `calendar_unmatched` and leaves ride intent untouched (decision 3); `match()` excludes `calendar_unmatched` rides across Schedule, Move, and sync; `match_by_hand()` still matches that ride and clears its `calendar_unmatched` row on success so a later Unmatch records it again.
   - Added unit tests in `cyclotron/calendar/tests/test_matching.py` (auto-match after unmatch, Move away and back, hand-match clearing memory, second ride on same day still matching) and a web test in `cyclotron/web/tests/test_calendar_plan.py` (Unmatch in Session pop-up, then Schedule another session).
2. **Item 2 — Sync matches only new rides (done):**
   - Added optional `only: frozenset[int] | None = None` to `calendar.match()` in `cyclotron/calendar/_matching.py`.
   - Updated `cyclotron/sync/_work.py` (`activities_pass()`) to collect `stored_ids` returned by `activities.add_from_fit()` and call `calendar.match(athlete_id, only=frozenset(stored_ids))` only when `stored_ids` is non-empty.
   - Added tests in `cyclotron/calendar/tests/test_matching.py` (`only` with non-candidate/empty sets, restricting candidates, `noted` skipping intent copy) and `cyclotron/sync/tests/test_sync.py` (old vs new named ride on same day; storing nothing skips `calendar.match`).
3. **Item 3 — Optional Weight (kg) on `/setup` (done):**
   - Added `WEIGHT_KG = (30, 200)` to `cyclotron/athletes/_profile.py` and exported it in `cyclotron/athletes/api.py`.
   - Updated `cyclotron/web/templates/setup.html`: updated intro line (`"Once only. Garmin weigh-ins replace the weight you enter here."`) and added optional `Weight` (`kg`) row between Birth date and FTP using `row(...)` with help text `"Optional. Used for W/kg and kJ/kg until Garmin sends a weigh-in."`.
   - Updated `cyclotron/web/_setup.py` to validate optional weight with `athletes.number(..., *athletes.WEIGHT_KG, whole=False)` (comma decimal supported) and save via `athletes.add_value(me["id"], "weight", weight, "onboarding", today)`.
   - Added tests in `cyclotron/web/tests/test_pages.py` (`72,5` decimal, empty weight, invalid weight keeping typed values, same-day Garmin weigh-in superseding onboarding weight, intro text check).
4. **Version bump (done):** bumped `2.1.0` -> `2.1.1` in `pyproject.toml` and `cyclotron/platform/api.py`.

## 3. Choices and findings
1. **Item 1 table design & cascade check:** Keyed `calendar_unmatched` on `(athlete_id, activity_id)` (ride-level, because `move` and version adoption replace session rows with new ids in `_sessions.py:69-97`). Checked `calendar_matches.activity_id` in `0001_calendar.sql:137-143`: it has no cross-module FK or cascade (`tests/test_tables.py::test_no_module_names_another_modules_table` forbids cross-module table references), so `calendar_unmatched` follows the exact same pattern with no invented delete/hide rule.
2. **Item 2 `noted` and `.importlinter`:** `coach | sync` are sibling layers in `.importlinter`, and `sync` runs in background threads without `web` in the call stack, so `sync` cannot pass `coach.noted_activities` without breaking a contract. Passing `only=frozenset(stored_ids)` from `sync/_work.py` satisfies rule 2 cleanly with all 6 contracts kept; freshly stored rides have no coach note yet, and `web` callers continue passing `noted=coach.noted_activities(me["id"])`.
3. **Item 3 weight limits, backfill rule, and `weigh_in` grep:**
   - Limits: `WEIGHT_KG = (30, 200)` kg, sourced from v1 (`CycloTron/app/routes/settings.py:209-214`, `0002_new_data_model.py:109`) and confirmed by JP on 16 Dec.
   - Backfill: weight is never filled backwards (`athletes/_values.py:9-10`, piece A rule 3), so rides before setup day still show `"No weight from Garmin"` — left untouched as instructed.
   - Grep for `weigh_in` across `cyclotron/`: Home, Activity page, and Settings read `values_on` and work with onboarding weight. Two places remain `weigh_in`-specific (left untouched as out of scope): `cyclotron/trends/_history.py:75` filters `if w.get("source") == "weigh_in":` for daily trend weight, and `cyclotron/web/_history.py:67` described Weight history as `"Your weigh-ins from Garmin. Never typed in here."` (changed after review, see section 8). The trend filter stays: a typed weight is not a measurement.

## 4. Commits on `gemini/m2-fixes`
1. `baeea09` — Remember hand-unmatched rides so automatic matching skips them
2. `bbb1eb7` — Limit sync auto-matching to newly stored rides
3. `2c6af68` — Add optional Weight (kg) field to first-login /setup
4. `18e639e` — Bump version to 2.1.1 for m2-fixes
5. *(this commit)* — Add m2-fixes report and update HANDOFF and TRACKER

## 5. Checks run (real output)
All run from repo root:
- `ruff format .`: `273 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 247 files, 843 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `354 passed, 1 warning in 126.59s`
- Files above 280 lines (all <= 300): `cyclotron/science/_ride_parts.py` (298), `cyclotron/web/_workout_form.py` (295), `cyclotron/science/_sections.py` (294), `cyclotron/web/tests/test_calendar_plan.py` (289, modified here), `cyclotron/web/tests/test_activity_extras.py` (285).

## 6. Local laptop & phone click-through
Tested against an isolated empty `CYCLOTRON_DATA_DIR` on `http://127.0.0.1:8749/` at `1280x800` (laptop) and `390x844` (phone):
- Signed up `test1`, verified `/setup` intro line and Weight (`kg`) row, confirmed invalid weight (`abc`) shows error and preserves typed values, checked zero horizontal overflow at `390x844`, saved with Weight `72,5`, confirmed Home displays `72.5 kg`.
- Seeded a named workout ride (`Made-up ramp`, `2026-01-05`), created and scheduled `Made-up ramp` on `2026-01-05`, verified auto-match, clicked Unmatch in the Session pop-up, scheduled a second `Made-up ramp` on `2026-01-05`, verified the ride stayed unmatched, and checked zero overflow at `390x844`.
- Logged out, signed up `test2`, completed `/setup` with Weight empty, confirmed Home shows `No weight from Garmin`.
- Zero console errors, zero 4xx/5xx responses.

## 7. Differences from task file & what could not be checked
- **Differences:** None. All three items and tests match `docs/gemini/task-m2-fixes.md`.
- **Could not check:** Real Garmin weigh-in sync against JP's live account/server (stubbed locally), and Unmatch against JP's real rides with FIT workout names on his server.

## 8. Change after Claude's review (16 Dec, JP's yes)
- Weight history now lists the setup weight, so its line "Never typed in here" was wrong. Changed to "Your Garmin weigh-ins, and any weight you entered at setup." in `cyclotron/web/_history.py:67`, and the guide line in `cyclotron/web/_history_guides.py:28` to "Your Garmin weigh-ins, and any weight you entered at setup, shown with a dashed 7-day average."
- Test: `test_setup_weight_decimal_and_garmin_weigh_in_supersedes` in `cyclotron/web/tests/test_pages.py` now opens `/history/weight` after setup and checks the typed 72.5 and the new line are shown and "Never typed in here" is gone.
- Review: `reviews/m2-fixes-review-16-dec.md` in the project files.

