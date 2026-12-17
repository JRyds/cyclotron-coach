# Report: Plan workout wording (`gemini/plan-workout-wording`, v2.3.2)

Built by Gemini on branch `gemini/plan-workout-wording` from `origin/claude/project-thread-rtr81y` (`ce277f0`, v2.3.1), following `docs/gemini/task-plan-workout-wording.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-plan-workout-wording.md` — working rules and task brief (parts A–D, version 2.3.2, token delta, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 14, and current status of drafts, reports, and branches.
3. `cyclotron/coach/house.md`, `cyclotron/coach/methods.md`, and `docs/d2/coaching-methods.md` — coach house rules, methods text, and D2 mirror (confirmed `house.md` is not mirrored in `docs/d2/coaching-methods.md`).
4. `cyclotron/calendar/_check_steps.py`, `cyclotron/calendar/_check_targets.py`, `cyclotron/calendar/_limits.py`, `cyclotron/calendar/api.py`, `cyclotron/activities/_input.py`, and `cyclotron/coach/_plan.py` — real `Workout`, `Step`, `Repeat`, `Target`, `activities.LABELS`, `CoachPlan`, `AddChange`, and `to_calendar_plan` definitions.
5. `cyclotron/coach/_plan_checks.py` and `cyclotron/coach/_flow.py` — `_validation_messages`, `check_plan`, retry prompt construction, and 300-character `CoachError` truncation.
6. `cyclotron/coach/tests/test_methods_text.py` and plan tests `test_plan_slice2.py` through `test_plan_slice5.py` — word baselines and fake-client plan test patterns.
7. `tests/test_version.py`, `pyproject.toml`, `cyclotron/platform/api.py`, `.github/pull_request_template.md`, `tools/pr_check.py`, and `docs/reports/coach-wording.md` (for the 1.4 tokens/word ratio).

## 2. Allowed values in `house.md` (source file and line)
Every allowed value and limit in the new `<workout>` definition came directly from the models:
- `Workout` fields (`name`, `notes`, `intent`, `items` with `min_length=1`) and `extra="forbid"`: `cyclotron/calendar/_check_steps.py` L121–126.
- `name` length `1-80` (`NAME_MAX = 80`) and `notes` length up to `512` (`NOTES_MAX = 512`): `cyclotron/calendar/_check_steps.py` L123–124; `cyclotron/calendar/_limits.py` L50–51.
- `intent` must be in `activities.LABELS` (`unstructured`, `easy`, `steady`, `hard`, `test_20min`, `test_5min`, `test_8min`, `test_ramp`, `test_cp`, `test_progression`) or omitted: `cyclotron/calendar/_check_steps.py` L125, L129–131; `cyclotron/activities/_input.py` L12–28.
- Discriminated union `Item = Annotated[Step | Repeat, Field(discriminator="item")]` (`"item": "step"` or `"item": "repeat"`): `cyclotron/calendar/_check_steps.py` L44, L103, L115.
- `Step` `extra="forbid"`: `cyclotron/calendar/_check_steps.py` L42.
- `Step.type` (`warmup`, `active`, `recover`, `rest`, `cooldown`, `other`): `cyclotron/calendar/_check_steps.py` L45; `cyclotron/calendar/_limits.py` L5–12.
- `rest` step has no target: `cyclotron/calendar/_check_steps.py` L83–84.
- `Step.duration_kind` and its sole length field:
  - `time` -> `duration_s` (`1` to `86399`): `_check_steps.py` L29, L47, L65–70; `_limits.py` L14, L46.
  - `distance` -> `duration_m` (`1` to `42949672`): `_check_steps.py` L30, L47, L65–68, L71–72; `_limits.py` L15, L47.
  - `lap_press` -> no length field: `_check_steps.py` L26–36, L47, L65–68; `_limits.py` L16.
  - `calories` -> `duration_kcal` (`1` to `4294967295`): `_check_steps.py` L31, L47, L65–68, L73–74; `_limits.py` L17, L48.
  - `hr_below`, `hr_above` -> `duration_pct` (`50` to `100`): `_check_steps.py` L32–33, L47, L65–68, L75–78; `_limits.py` L18–19, L43.
  - `power_below`, `power_above` -> `duration_pct` (`30` to `300`): `_check_steps.py` L34–35, L47, L65–68, L79–82; `_limits.py` L20–21, L42.
- `Target` `extra="forbid"`, default `kind="open"`, and `power_pct_ftp` (`low_pct`, `high_pct` in `30` to `300`, `low_pct <= high_pct`): `cyclotron/calendar/_check_targets.py` L17–25, L30–35, L63–66; `cyclotron/calendar/_limits.py` L42.
- `Repeat` `extra="forbid"`, `count` (`2` to `99`), `steps: list[Step]` (`min_length=1`, one level only): `cyclotron/calendar/_check_steps.py` L99–106; `cyclotron/calendar/_limits.py` L49.
- Non-ERG 3-minute minimum (`NON_ERG_MIN_S = 180` for `active` steps with power/HR targets): `cyclotron/calendar/_check_steps.py` L156–178; `cyclotron/calendar/_limits.py` L45 (the worked example uses 240 s work steps so it passes both ERG on and off).

## 3. What was built
- **Part A (`cyclotron/coach/house.md`, L41–60, 68 lines total):** Added the `<workout>` definition (fields, allowed values, extra-fields-refused rule, FTP percent never watts, step/repeat item tags) and one worked interval workout JSON example (10 min warm-up, 3x(4 min threshold + 3 min recover), 10 min cool-down) under the `plan` action bullet.
- **Part B (`docs/d2/coaching-methods.md` and `cyclotron/coach/tests/test_methods_text.py`):** Verified `docs/d2/coaching-methods.md` mirrors `methods.md` only and does not mirror `house.md` (grep for the `plan` action text has zero matches in D2), so `docs/d2/coaching-methods.md` was left unchanged. Updated `cyclotron/coach/tests/test_methods_text.py` (L11–19, L102–106, 116 lines) with the real slice 3 `house.md` count (`SLICE3_HOUSE_WORDS = 748`) and a named cap for this slice (`MAX_WORKOUT_WORDING_HOUSE_WORDS = 260`).
- **Part C (`cyclotron/coach/_plan_checks.py`, L12–36, 135 lines total):** Added `_ITEM_TAG_HINT` and `_is_workout_item_tag_error` so `union_tag_not_found` and `union_tag_invalid` errors at `workouts.<key>.items.<n>` produce: `workouts.<key>.items.<n>: every workout item needs "item": "step" or "item": "repeat". A step also needs type, duration_kind, a duration and a target; a repeat needs count and steps.` (180 chars for a 1-letter key, fitting inside `_flow.py`'s 300-character cut). All other validation errors keep their original Pydantic message.
- **Version bump (`pyproject.toml` L3, `cyclotron/platform/api.py` L13):** Bumped `2.3.1` -> `2.3.2`.

## 4. Token delta added per coach call
Using the `1.4` tokens/word ratio from `docs/reports/coach-wording.md`:
- `house.md` before: **748 words** (49 lines).
- `house.md` after: **984 words** (68 lines).
- Added: **+236 words** -> **about 330 tokens per call** (`236 × 1.4 = 330.4`).
- Share of a call: **about 5.1% of the cached system prompt** (`house.md` 984 + `methods.md` 3,617 = 4,601 words, ~6,441 tokens), and a smaller share of a full call once the `athlete`, `package`, and `conversation` blocks are included (served from Anthropic prompt cache on cache hits).

## 5. Tests added
- `cyclotron/coach/tests/test_plan_workout_wording.py` (105 lines, 4 tests):
  1. `test_house_workout_example_parses_and_validates_for_erg_on_and_off` — extracts the fenced ```json block from `house.md`, parses it, and checks `calendar.check_workout` returns `[]` for both `erg_on=True` and `erg_on=False`.
  2. `test_house_workout_example_works_in_full_plan_reply` — puts the extracted example in a fake-client `plan` reply and verifies a plan card is stored with no `CoachError`.
  3. `test_missing_item_tag_refused_with_plain_message_in_retry_and_coach_error` — reproduces the 17 Dec missing-`item` shape twice via `Fake`, verifying no card is stored and both the retry prompt and final `CoachError` contain the full plain sentence within the 300-character cut.
  4. `test_invalid_item_tag_gets_plain_message_and_other_errors_unchanged` — verifies `union_tag_invalid` (`"item": "block"`) gets the plain sentence and a non-tag error (`intent: "turbo_blast"`) keeps its existing message.
- `cyclotron/coach/tests/test_methods_text.py` (116 lines) — updated `house.md` word-count baseline and cap.

## 6. Commits on `gemini/plan-workout-wording`
1. `577a132` — `Define workout format and worked example in house.md`
2. `dc0b948` — `Add plain message for missing or invalid workout item tags`
3. `a716706` — `Add tests for house.md workout example, item-tag message, and word cap`
4. `defefc5` — `Bump version to 2.3.2 for plan-workout-wording`
5. *(this commit)* — `Add plan-workout-wording report and update HANDOFF and TRACKER`

## 7. Checks run (real output)
All run from the repo root:
- `ruff format .`: `1 file reformatted, 324 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 271 files, 1051 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `429 passed, 1 warning in 128.47s (0:02:08)`
- **File line counts:** Modified/new files: `cyclotron/coach/house.md` (68), `cyclotron/coach/_plan_checks.py` (135), `cyclotron/coach/tests/test_methods_text.py` (116), `cyclotron/coach/tests/test_plan_workout_wording.py` (105), `cyclotron/platform/api.py` (44), `pyproject.toml` (19). Existing repo files > 280 lines (none touched here; all <= 300): `cyclotron/science/_ride_parts.py` (298), `cyclotron/web/_workout_form.py` (295), `cyclotron/calendar/tests/test_accept_checks.py` (294), `cyclotron/science/_sections.py` (294), `cyclotron/web/static/ride.js` (289), `cyclotron/web/tests/test_calendar_plan.py` (289), `cyclotron/web/tests/test_activity_extras.py` (285), `tests/test_plan_slice6.py` (283), `tools/traceability.py` (282).
- **Page click-through:** no page changed.

## 8. Differences from task file
- None. (`docs/d2/coaching-methods.md` was left untouched per Part B because `house.md` is not mirrored there.)

## 9. What I could not check
- A real plan call on JP's server (Claude and JP check this).
