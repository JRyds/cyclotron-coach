# Report: plan-fixes (v2.4.0)

Branch: `gemini/plan-fixes` (from `origin/claude/project-thread-rtr81y`, `a44c160`).
Task file: `docs/gemini/task-plan-fixes.md` (queue item 15, JP's yes 17 Dec 2026).

## Files read (Step 0)
- `docs/gemini/rules.md`, `docs/gemini/task-plan-fixes.md`, `docs/HANDOFF.md`, `docs/TRACKER.md`
- `cyclotron/coach/house.md`, `cyclotron/coach/methods.md`, `docs/d2/coaching-methods.md`, `cyclotron/coach/tests/test_methods_text.py`, `cyclotron/coach/tests/test_plan_workout_wording.py`
- `cyclotron/coach/_checks.py`, `_flow.py`, `_plan.py`, `_plan_checks.py`, `_plan_part.py`, `_package.py`, `_client.py`, `_store.py`, `_view.py`, `migrations/0001_coach.sql`, `migrations/0002_plan.sql`
- `cyclotron/calendar/_check_steps.py`, `_limits.py`, `_figures.py`, `_accept_plan.py`, `api.py`
- `cyclotron/web/_plan_card.py`, `_workout_chart.py`, `_workouts.py`, `_calendar.py`, `_calendar_plan.py`, `_profile.py`, `_numbers.py`, `_common.py`, `static/style.css`, templates `_plan_card.html`, `_step_chart.html`, `calendar.html`, `profile.html`, `settings/profile.html`, `settings/numbers.html`, `saw.html`, `workout.html`, `workout_edit.html`, `base.html`, plus v1 `CycloTron/app/templates/settings/ftp.html`
- `cyclotron/analysis/_store.py`, `cyclotron/activities/_store.py`, `cyclotron/athletes/api.py`, `_profile.py`, `_values.py`, `_profile_models.py`, `cyclotron/trends/_days.py`
- `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py`, `.importlinter`

## What was built (Parts A to H)

### A. Coach text (`ae982a9`)
- `cyclotron/coach/methods.md` (lines 5, 73–75, 91, 95, 128–143) and identical body in `docs/d2/coaching-methods.md`: applied all 11 voice/planning replacements, 3 "How you write" additions (no figure paths/keys/section numbers, no sourcing/published-rule talk, at most 3 numbers in chat/plan replies with morning readings in words), and 3 "Planning" additions (easy rides ≤ 30 min one step/target, ~150-word plan reply, `plan.ftp_check.on` rule).
- `cyclotron/coach/house.md` (lines 31, 41–50): added path-only-in-`figures` rule, `w1`–`w99` workout keys and naming by `name`, new plan fields (`plan.ride_minutes_by_week`, `plan.max_week_ride_minutes`, `plan.above_threshold_rides_by_week`, `plan.ftp_check`) and all-sports note on `day.usual_load`/`load`, 180 s non-ERG rule for every timed step, and updated worked example key from `A` to `w1` (recover already 180 s).
- `cyclotron/coach/tests/test_methods_text.py`: updated required/removed phrase guards, D2 parity check, and named word-count baseline constants for `plan-fixes`.

### B. 3-minute rule for every step (`b69638b`)
- `cyclotron/calendar/_check_steps.py` (`athlete_problems`, lines 156–173): without ERG, refuses every timed step (`duration_kind == "time"` and `duration_s < NON_ERG_MIN_S`) regardless of step type or target, inside repeats too, with the exact new message: `"Without ERG every step must last at least 3 minutes. Use longer efforts and recoveries, not steps without a target."`
- `cyclotron/calendar/tests/test_workouts.py`: updated `test_non_erg_three_minute_rule` to test 2-minute no-target recover, repeat steps, exact message, ERG-on acceptance, 180 s, and untimed steps.

### D. Plan inputs (`52f9821`)
- `cyclotron/coach/_plan_part.py` (lines 1–145): raised `LOOKBACK_DAYS` from 14 to 42; added `_ride_minutes_by_week` (6 prior ISO weeks + current week, cycling only, hidden excluded), `max_week_ride_minutes` (`max(60, round(1.5 * peak))`), `above_threshold_rides_by_week` (per ISO week in plan window, replacing `this_week_above_threshold_rides`), and `ftp_check_for` (`on` when `ftp > 1.2 * from_rides`, else `False`; `from_rides` `None` when no estimate).
- `cyclotron/coach/_plan.py` and `cyclotron/coach/_plan_checks.py`: updated basis docstrings and check messages to `"in the last 6 weeks"`.
- `cyclotron/coach/tests/test_plan_inputs.py`, `test_plan_slice3.py`, `test_plan_slice4.py`: added tests for 42-day lookback, weekly minutes/cap/floor 60, `above_threshold_rides_by_week`, and `ftp_check` on/off/missing.

### C. Code checks on coach replies and plans (`e930356`)
- `cyclotron/coach/_checks.py` (lines 17–56, 115–238): added `voice_problems` refusing known figure paths, forbidden hand-back/sourcing phrases (case-insensitive), and workout key tokens (`\bw[1-9][0-9]?\b`) on reply text, note headline/opening/summary/section titles & bodies/conditions/looking ahead, card summary & reason, and week reasons; added `MAX_PLAN_REPLY_WORDS = 200` cap on plan replies.
- `cyclotron/coach/_plan.py` (lines 11, 125–128): enforced `^w[1-9][0-9]?$` on `CoachPlan.workouts` keys.
- `cyclotron/coach/_plan_checks.py` (lines 14–16, 51–133, 163): added week-reason voice check, weekly riding-minutes cap check against `plan.max_week_ride_minutes` (already ridden + planned from today on, excluding missed sessions), and weekly hard-session cap (refuse > 2 counting `_ride_above_threshold` + planned workouts with `intent == "hard"` or power `high_pct > 105`).
- `cyclotron/coach/tests/test_plan_checks_voice.py` (+ existing plan tests updated to `w1`): tests for every voice-check case, key format, 200-word cap, size cap excluding missed, 2-vs-3 hard sessions, and retry/300-char `CoachError`.

### E. FTP line on Settings > Your numbers (`e9de018`)
- `cyclotron/web/_numbers.py` (lines 17, 65–72) and `cyclotron/web/templates/settings/numbers.html` (line 9): added one line under the FTP row when `ftp > 1.2 * estimated_ftp`: `"Your rides suggest about {from_rides} W (95% of your best 20 minutes on {date})."` Hidden when off or missing. Layout uses existing `settings-help` class (from v1 `settings/ftp.html`), no new styles.
- `cyclotron/web/tests/test_numbers_ftp_check.py`: tests shown, hidden (under 1.2×), and missing estimate.

### F. Plan card and Calendar (`30ccc3f`)
- F1 `cyclotron/web/_plan_card.py` (lines 20–31): week lines now `"Week of 14 December: {reason}."`; removed `"Because of ..."`.
- F2 `cyclotron/web/_workout_chart.py` (`plan_steps`), `cyclotron/web/_plan_card.py`, `cyclotron/web/templates/_plan_card.html` (lines 29–40), `cyclotron/web/static/style.css` (`.plan-steps`, `.plan-steps-sub`): lists every step under each added workout's chart (`"{name} · {duration} · {target}"`, repeats shown once as `"4 x"` with indented steps).
- F3 `cyclotron/calendar/_figures.py` (`Bar.no_target`, `_height`, `chart`), `cyclotron/web/_workout_chart.py`, `cyclotron/web/templates/_step_chart.html`, `cyclotron/web/static/style.css` (`.sbar.sbar-open`): bar heights by zone level (`level / 7 * 100%` for power via `science.POWER_PERCENTS`, `level / 5 * 100%` for HR via `science.HR_PERCENTS`); no-target steps render hatched at the lowest level (`14.3%`) with existing palette tokens.
- F4 Plain step and target names on CycloTron pages only (stored values and `calendar._limits` / `calendar._figures` Connect/Garmin names untouched). Places changed:
  1. `cyclotron/web/_workout_chart.py`: added `PLAIN_STEP_TYPES` (`Warm-up`, `Work`, `Recovery`, `Rest`, `Cool-down`, `Other`), `PLAIN_TARGET_KINDS` (`Power`, `No target`), `plain_target`, `plain_steps`, `plan_steps`; applied in `summary` (workout builder folded lines) and `chart_view` (step chart tooltips/aria-labels on plan card, workout page, and builder).
  2. `cyclotron/web/_workouts.py`: passed `wchart.PLAIN_STEP_TYPES` / `wchart.PLAIN_TARGET_KINDS` to `workout_edit.html` and `wchart.plain_steps(figs["steps"])` to `workout.html`.
  3. `cyclotron/web/templates/workout_edit.html` (line 136): updated non-ERG help text to match Part B.
- F5 `cyclotron/web/templates/calendar.html` (lines 52–74): compact Calendar plan band showing summary, reason, notice (if any), Accept/Decline, and `"See the plan"` link to `/coach?thread={thread_id}`; full card stays in Coach chat.
- F6 `cyclotron/web/_calendar_plan.py` (`planned_seconds`, lines 160–164): excludes missed sessions (`if not s.missed`).
- `tools/seed_plan_card.py`, `cyclotron/web/tests/test_plan_card.py`, `cyclotron/web/tests/test_plan_fixes_ui.py`: updated seed keys to `w1`–`w3` and added unit + integration tests for F1–F6.

### G. Data and forms (`57abee3`)
- G1 `cyclotron/analysis/_store.py` (`cp_from_rides`, lines 100–113): excludes hidden activities via `activities.list(..., hidden=True)` (import contracts kept).
- G2 `cyclotron/web/_profile.py` (lines 48–68, 100–106) and `cyclotron/web/templates/settings/profile.html` (lines 38–53): Other activities input gets `maxlength="60"`, visible `"Up to 60 characters."` hint, and a field error instead of silent `[:60]` truncation; Injuries replaced with Yes/No select `"Any injuries or niggles?"` (`No` sets `none: true`, `Yes` reveals the injuries list).
- G3 `cyclotron/athletes/_profile.py` (`settings_on`, lines 104–125): falls back to coach profile `indoor_setup.erg` when `ride_settings.erg` is null.
- Tests added in `cyclotron/analysis/tests/test_process.py`, `cyclotron/athletes/tests/test_values.py`, `cyclotron/web/tests/test_profile_form.py`.

### H. What the coach saw and event log (`b5a6240`)
- `cyclotron/coach/migrations/0003_call_package.sql`: adds nullable `package_id` and `refused` (`0`/`1`) on `coach_calls` plus `coach_calls_by_package` index.
- `cyclotron/coach/_client.py`, `_store.py`, `_flow.py`: attaches `call_id` to `BadReply`, marks refused tries, links all tries (refused and accepted) to the saved package, and updates `calls_for_package` to return linked calls as well as legacy `coach_messages`-linked calls.
- `cyclotron/coach/_view.py` (`OPUS_55_USD_PER_M`, `_call_totals`, `what_the_coach_saw`) and `cyclotron/web/templates/saw.html`: marks refused calls with `"Refused"` and shows a `Total` footer row with token sums and `"about $X"` for `claude-opus-5-5` only ($4 input, $20 output, $0.20 cache read, $5 cache write per million tokens).
- `cyclotron/coach/_flow.py` (line 67): event log refusal line now logs `Coach {kind} reply refused (try ...)`, not `{stage}`.
- Tests added in `cyclotron/coach/tests/test_saw_calls_and_log.py` (including migration 0003 on a pre-0003 SQLite database) and `cyclotron/web/tests/test_plan_fixes_ui.py`.

## Words and tokens added per call (system prompt, cached)
- `cyclotron/coach/methods.md`: `3,617` → `3,668` words (**+51 words**, ~**+71 tokens**).
- `cyclotron/coach/house.md`: `984` → `1,105` words (**+121 words**, ~**+169 tokens**).
- Combined system prompt delta: **+172 words** (~**+240 tokens**, cached across calls).

## Commits on `gemini/plan-fixes`
1. `ae982a9` — Part A: Update coach voice and planning rules in `methods.md` and `house.md`
2. `b69638b` — Part B: Enforce 3-minute non-ERG minimum on every timed step
3. `52f9821` — Part D: Add 42-day lookback, weekly ride cap, above-threshold by week, and `ftp_check` to `plan_part`
4. `e930356` — Part C: Add voice check, `w1`–`w99` keys, 200-word cap, and weekly size/hard-session checks
5. `e9de018` — Part E: Show rides-based FTP suggestion line on Settings > Your numbers
6. `30ccc3f` — Part F: Update plan card, zone step chart, plain step names, Calendar band, and planned time
7. `57abee3` — Part G: Exclude hidden rides from CP, update profile form, and fall back to profile ERG
8. `b5a6240` — Part H: Link refused coach calls to saved packages, add totals to What the coach saw, and log call kind
9. *(final commit)* — Bump version to `2.4.0`, update e2e plan test keys and test table isolation, add this report, and update `docs/TRACKER.md` and `docs/HANDOFF.md`

## Checks run and outputs
- `ruff format .`: `333 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 277 files, 1093 dependencies. ... Contracts: 6 kept, 0 broken.`
- `pytest -q`: `450 passed, 1 warning in 156.78s (0:02:36)`
- Click-through on local test copy (`http://127.0.0.1:8749`, temp `CYCLOTRON_DATA_DIR`, seeded with `tools/seed_plan_card.py` and a 2-call refused+accepted `saw` package) at laptop (`1280x800`) and phone (`390x844`) widths: `/calendar` (compact band + "See the plan"), `/coach?thread=1` (full plan card, no "Because of", step charts + step lists including `4 x` repeat), `/workouts/1` (plain names, no "Custom Power"), `/settings/profile` (Yes/No injuries toggle, 60-char maxlength & hint), `/settings/numbers`, and `/saw/1` (`Refused` badge + `Total (about $0.09)`). All 6 returned HTTP 200 with zero browser console errors.

## Differences from `docs/gemini/task-plan-fixes.md`
- Part D was committed immediately before Part C so Part C's weekly cap and hard-session checks tested directly against Part D's real `plan_part()` output with no temporary shims; every commit is still one part.
- Existing e2e tests (`tests/test_plan_slice5_e2e.py`, `tests/test_plan_slice6.py`) and `tools/seed_plan_card.py` were updated from `"A"` to `"w1"` workout keys to satisfy C2.
- No scope changes.

## What I could not check
- A real Plan ahead call (Claude and JP check this).
