# Report: Milestone 2 — Planned sessions (`gemini/m2-planned-sessions`)

Built by Gemini (4a + 4b) on branch `gemini/m2-planned-sessions` from `claude/project-thread-rtr81y`, following `docs/drafts/m2-planned-sessions.md` (sections 1–14, revised 16 Dec) and `docs/reviews/m2-planned-sessions-review-16-dec.md`. Held for Claude's review; never merged to live.

## 1. What was done

### Part 4a — `calendar` module & `/workouts` library/builder
1. Added the `cyclotron/calendar/` vertical slice with 8 `STRICT` tables (all carrying `athlete_id`): `calendar_workouts`, `calendar_workout_versions`, `calendar_workout_steps`, `calendar_workout_targets`, `calendar_sessions`, `calendar_matches`, `calendar_notes`, `calendar_changes`.
2. Implemented workout/step/repeat/target validation (annex C.17.1–2, E.24, non-ERG 3-minute rule), half-up live watts/bpm via `science.pct_of` + `athletes.values_on()`, versioned edits moving today-and-later unmatched sessions, soft-delete preserving past/matched sessions, session/note CRUD, automatic + manual matching, Unmatch leaving intent intact (decision 3), and `coach.noted_activities()` so intent is copied only when a ride has no coach note (decision 2).
3. Wired `.importlinter` contract, `tests/test_annex_constants.py` (`BUILT` + `TAG_GROUPS`/`TAGS` difference), and `/workouts` library, detail, builder, duplicate, and delete pages.

### Part 4b — Calendar planned-session UI (`/calendar`)
1. **New web modules (keeping `_calendar_view.py` untouched at 279 lines):**
   - `cyclotron/web/_calendar_plan.py`: `CATEGORIES` (`Workouts`, `Goals`, `Notes`, `Daily load`, `Weigh-ins`), `PlannedCard` + execution score/ERG completion from `analysis.bundle()`, Dated Goals read directly from `athletes.coach_profile()` (`goals` section, `by` field), `enrich_days()` merging matched rides into single cycling cards, `earliest_day()`, `day_plan()`, and planned cycling time totals (decision 1: sum of timed steps, no "plus N open" note).
   - `cyclotron/web/_calendar_sessions.py`: Workout chooser (`GET /calendar/add/workout`), `POST /calendar/sessions` (unified for `/workouts/<id>`, chooser, and drag-and-drop), Session pop-up (`GET /calendar/sessions/{id}`), `move` (`>= today`), `remove`, manual `match` (on **today AND past days**), and `unmatch`.
   - `cyclotron/web/_calendar_notes.py`: Add, pop-up, edit (replacement row), and delete routes for local Calendar Notes.
2. **Calendar routes, templates, JS, CSS (layout ported from v1 `origin/main` `1237691`):**
   - Opened `Next` navigation in Month and Week views to future dates (2000–2100); `Prev` stops at earliest stored activity, health reading, weigh-in, planned session, or note.
   - Added per-day `+` Add menu (`Workout`, `Note`), Workout Library side panel (`_cal_chooser.html`), Session & Note pop-ups (`_cal_pop.html`, `calendar_pop.html`, no Garmin send block and no `.fit` Download button), Note form (`calendar_note.html`), Planned vs done + Notes + Goals in the Day pop-up (`_cal_day_pop.html`), and drag-and-drop in `cyclotron/web/static/calendar.js` (pop-ups handled by `popout.js`).
   - Added end-to-end tests in `cyclotron/web/tests/test_calendar_plan.py` and updated the M1 `Next`-disabled assertions in `cyclotron/web/tests/test_calendar.py`.

## 2. Commits on `gemini/m2-planned-sessions`

1. `11cc3f5` — Add calendar vertical slice, migrations, matching, and contracts (4a)
2. `28a2329` — Add /workouts library and builder UI (4a)
3. `facbf08` — Add Calendar planned-session UI, chooser, pop-ups, notes, goals, and planned totals (4b)
4. `a9aae21` — Polish M2 calendar cards (inline icon + compact `"15:00+"`), interactive step chart (time x-axis + hover/tap bar tooltips), and compact workout builder (single-line step rows + sticky right-hand actions) (JP review fixes)
5. `148bc86`, `7a26b82` — Standardise calendar card rhythm: single-line `[icon] Title` header (ellipsised with hover title) and flush-left details underneath (signed off by JP 16 Dec)

## 3. Checks run and results

All run from repo root on `7a26b82`:
- `ruff format .`: pass (269 files left unchanged)
- `ruff check .`: pass (All checks passed)
- `lint-imports`: pass (6 contracts kept, 0 broken)
- `pytest -q`: **344 passed**, 0 failed (includes `tests/test_file_sizes.py`, `tests/test_tables.py`, `tests/test_annex_constants.py`, `cyclotron/calendar/tests/*`, `cyclotron/web/tests/test_calendar.py`, `test_calendar_plan.py`, `test_workouts.py`)

## 4. Laptop & phone click-through

Tested live against `http://127.0.0.1:8743/` (`jp-preview` / `previewpass123`) at `1280x800` (laptop) and `390x844` (phone):
- Verified `/workouts/new` creation, `/calendar` Month & Week views, future month navigation (`January 2027` + `Today`), Filter by Category (all 5 calendar categories), Dated Goal (`Spring Gran Fondo`), `+` Add -> Workout chooser panel, scheduling, magenta planned card + `(15:00 planned)` totals, Session pop-up & Reschedule, `+` Add -> Note (`Core strength`), Note pop-up, Day pop-up (`Planned vs done` + `Notes`), and full-screen modals at phone width.
- **Bugs caught and fixed during click-through (both covered by tests/re-verified):**
  1. `calendar_note.html` imported `csrf()` without Jinja `with context`, emitting an empty CSRF token (`403 Forbidden` on `POST /calendar/notes`). Fixed to render `<input type="hidden" name="csrf_token" value="{{ csrf_token }}">` directly and asserted in `test_calendar_plan.py`.
  2. `.chooser .cal-text` was hidden under the phone `@media (max-width: 40em)` `.cal-text { display: none; }` rule. Added `.chooser .cal-text { display: flex; }` in `style.css` and re-verified at `390x844` with zero horizontal overflow.
- **Final state:** Zero JS console errors, zero 4xx/5xx responses.

## 5. Open items / notes for Claude's review

1. **Auto-match `noted` set in `sync`:** `cyclotron/sync/_work.py` calls `calendar.match(athlete_id)` without `noted`, because `sync` and `coach` are sibling layers in `.importlinter` (a newly synced ride has no coach note yet, so automatic match on import cannot invalidate a note; manual match in `web` passes `noted=coach.noted_activities(athlete_id)`).
2. **Chooser overlay at `1280px`:** On laptop `1280x800`, v1's fixed-right `.chooser` (`320px`) overlaps the rightmost column (`Sunday` / `Weekly Totals`) while open — matching v1's `style.css` (`position: fixed; right: 0;`). Worth noting if JP wants the grid to narrow instead of being overlapped.
3. **`.fit` workout download & Intervals.icu push:** Kept out of Milestone 2 as agreed (Milestone 4).
4. **Onboarding bug/gap flagged by JP (16 Dec) — initial weight missing from `/setup`:** `cyclotron/web/templates/setup.html:9` currently states `"Weight comes from your Garmin weigh-ins, so it isn't asked here"` and `cyclotron/web/_setup.py` does not collect weight. Athletes without a Garmin smart scale (or without a weigh-in in the last 90 days) start with no weight, leaving W/kg and kJ/kg blank. For the next build: add an **optional** `Weight (kg)` field on `/setup` saved via `athletes.add_value(..., "weight", kg, "onboarding", today)`, while letting Garmin weigh-ins supersede it automatically when present.

## 6. Local laptop preview

Running on `http://127.0.0.1:8743/` (seeded with `jp-preview` / `previewpass123`, `Sweet Spot 2x15` scheduled on Dec 18, `Core strength` note on Dec 16, `Spring Gran Fondo` dated goal on Dec 21, and a sample ride on 2026-01-05).
