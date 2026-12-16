# Review: Milestone 2 planned sessions draft (Claude, Opus, 16 Dec 2026)

Read-only. Nothing edited, committed or pushed.
Sources: v2 `JRyds/cyclotron-coach` branch `claude/project-thread-rtr81y` at `1f55710`; v1 `JRyds/cyclotron` `main` at `1237691`.
Draft reviewed: `docs/drafts/m2-planned-sessions.md` (98 lines, Gemini, 12 Dec).

## Files read

v2 docs
1. `docs/HANDOFF.md`: roles, milestones 1-5 (lines 18-25), queue items 4a/4b for the M2 build (still says branch from `gemini/m1-diary`).
2. `docs/TRACKER.md`: M2 draft "waiting", "sound, 2 small fixes; needs JP's yes".
3. `docs/drafts/m2-planned-sessions.md`: the draft.
4. `docs/reports/drafts-review-15-dec.md`: yesterday's review. M2 "sound", fix D3 table list, allow Unmatch, `.fit` download in M4.
5. `docs/reports/m2-m3-drafts.md`: Gemini's report of the drafts and of JP's 12 Dec choices.
6. `docs/gemini/task-m2-m3-drafts.md`: Gemini's job file for the drafts.
7. `docs/gemini/rules.md`: v1 layout rule, 300/150 line limits, checks.
8. `docs/drafts/m3-coach-month.md`: what milestone 3 expects from milestone 2.
9. `docs/d3/technical-design.md` sections 1.1, 1.2, 1.4, 2, 7.2, 10, 10a.
10. `docs/d3/traceability.md`: rows for planning and workouts.
11. `docs/d4/screens.md`: menu, action cards, "Later".
12. `docs/d2/sports-science-reference.md` sections 11, 12, 14 and the v1 coverage table.
13. `docs/d2/v1-rules-carried.md` C.5.10, C.17, Part E 24-26.
14. `docs/reviews/workout-push-research.md` and `docs/gemini/task-workout-push.md`: the Intervals.icu route for M4.
v2 code, tests, CI
15. `.importlinter`: `calendar` layer reserved.
16. `cyclotron/web/_calendar.py`, `_calendar_view.py`, `templates/base.html`: the built diary calendar and menu.
17. `cyclotron/activities/_input.py`, `api.py`, `_store.py`: intents, `set_input`, `workout_name`.
18. `cyclotron/athletes/_profile_clean.py`: goal shape.
19. `cyclotron/coach/_package.py`: what makes a coach note go out of date.
20. `cyclotron/science/_zones.py`: half-up rounding.
21. `tests/test_tables.py`, `tests/test_file_sizes.py`, `tests/test_annex_constants.py`, `.github/workflows/ci.yml`, `tools/pr_check.py`.
v1
22. `app/workouts.py`, `app/plan.py`, `app/calendar_view.py`, `app/activity_log.py`, `app/routes/calendar.py`.
23. `app/templates/calendar.html`, `_cal_pop.html`, `workout.html`, `workouts.html`; `app/migrations/0021_workouts_to_connect.sql`; last commit (`docs/SPEC-V2.md`).
Not read: v1 `builder.js`, `calendar.js`, `workout_edit.html`, `_step_chart.html`, `calendar_note.html`, migration `0022`; v2 `docs/drafts/m1-diary-screens.md`; `docs/d2/coaching-methods.md` only searched for planning words.

## 1. What the draft proposes

1. A new `calendar` module with 7 tables: workouts, workout versions, steps, targets, sessions, matches, calendar notes.
2. Workout library and builder pages (`/workouts`), copied from v1: steps, one level of repeats, targets stored as % of FTP or max HR and shown as watts and bpm.
3. Calendar opens to future months; each day gets a + menu (Workout, Note); sessions move by drag or a "Reschedule to" date.
4. Planned card in magenta; "Missed" when the day is past and nothing matched; a matched card joins plan and ride and shows the workout score when there is one.
5. Matching: automatic by same day and exact workout name; by hand on today and past days; the plan's intent is copied onto a ride that has none; Unmatch proposed.
6. Day pop-up gets a Planned vs done list; week and month totals show planned time.
7. Goals with a date are shown from the coach profile; notes are local, never sent.
8. Left out: sending to Garmin or Intervals.icu, AI calls, `.fit` download.

## 2. Checked against sources

Correct:
1. Every workout limit matches v1 `app/workouts.py:30-77`: step types, 8 duration kinds, 7 target kinds, 30-300% FTP, 50-100% max HR, cadence 1-255, 86,399 s, 42,949,672 m, 4,294,967,295 kcal, repeats 2-99, name 80, notes 512, step note 200, 180 s without ERG. `CHART_OPEN_S = 300` at `workouts.py:442`.
2. Matching rules match v1 `plan.py:224-257` and annex Part E 25 (`v1-rules-carried.md:1217`). Matched sessions cannot move: `plan.py:123`. Edits move only today-and-later unmatched sessions: `plan.py:151-180`. Delete keeps past and matched: `plan.py:193-209`. Intent copy only onto an untagged ride: `plan.py:212-221`, annex C.5.10 (`v1-rules-carried.md:136`).
3. v1 offered "Match a ride" only once a session was Missed: `_cal_pop.html:41-52`, `routes/calendar.py:281`. The draft's "today too" is a real fix.
4. Half-up formula is already in v2: `science/_zones.py:29-38` (`half_up`, `pct_of`).
5. The 6 tests and Easy/Steady/Hard exist in v2: `activities/_input.py:12-27`. v1 had 9 tags: `activity_log.py:21-40`.
6. Filter state already in the browser session: `web/_calendar.py:18,47-62`. Year range 2000-2100: `web/_calendar.py:73`.
7. Menu is already 5 items with Calendar: `web/templates/base.html:31-35`.

Wrong or unsourced:
8. Goal field is `by`, not `by_date`: `athletes/_profile_clean.py:125` (draft line 29).
9. v1 line numbers are off by 2-5 lines in several places (draft lines 25, 29, 36, 45-46, 59, 63). The files and rules cited are right.
10. "Planned time" in week and month totals (draft line 53): not in v1 (`app/calendar_view.py` has no planned total). Marked (Y), but I can't find JP's own words for it in the repo. Unknown.
11. Workout intents leave out "Unstructured" (draft line 74). Sensible, but not marked as a choice.
12. "Workouts button mirroring the D4 menu" (draft line 22): D4 says "Plan joins in 2.2" (`d4/screens.md:20`). The Calendar link already replaced that; D4 is out of date, not the draft.
13. Annex Part E 24 still says workouts are "Release 2.3" (`v1-rules-carried.md:1216`); D3 puts them in 2.2 (`technical-design.md:479`). Doc tidy-up.

## 3. Fit with what JP agreed and with the module rules

1. Roadmap: matches milestone 2 as written in `HANDOFF.md:21-22` (add, move, edit future sessions; planned vs done per day). No AI, nothing sent: matches milestones 3 and 4 coming later.
2. Module rules: `calendar` is already a reserved layer (`.importlinter`), below `coach | sync` and above `trends`/`analysis`/`activities`/`athletes`. Every call the draft needs goes downward (`activities.set_input`, `activities.list`, `athletes.values_on`, `science.pct_of`). Tables named `calendar_*` with `athlete_id` and STRICT pass `tests/test_tables.py`. No conflict.
3. Built calendar: M1 lives in `web` only (`web/_calendar.py`, `_calendar_view.py`). M2 adds to it; no conflict, but see file size below.
4. Conflicts with D3, not fixed since yesterday:
   - D3 §2 table list (`technical-design.md:224`) still says `calendar_goals`, `calendar_versions`, no notes table.
   - D3 §1.1 (`technical-design.md:61`) says `calendar` owns goals and phases. The draft keeps goals in the coach profile (`athletes`). One of the two must change.
   - D3's interface for `calendar` is `current()`, `propose()`, `accept()`, `match()`. The draft names only `match(athlete_id)`.
   - `docs/d3/traceability.md:130,204-205,618-623` names the module `plan` and tests under `cyclotron/plan/tests/`; `connect` instead of `dispatch`. `tests/test_annex_constants.py:16-30` checks only modules listed in `BUILT`, so v1's workout constants would go unchecked unless the names are fixed and `calendar` is added to `BUILT`.

## 4. Gaps and risks

1. Rework risk for M3. M3 needs each session to carry who placed it (`source`: athlete or coach) and a record of each accepted plan change (`m3-coach-month.md:18,34-35,49`). The draft puts `source` on workouts only (line 75). v1 had it on sessions too (`0021_workouts_to_connect.sql:144`). Add both now, or M3 changes tables already holding data.
2. File size. v1's code for this is `workouts.py` 748 lines, `plan.py` 418, `routes/calendar.py` 534, `routes/workouts.py` 642. The limit is 300 per file and 150 for `api.py`, checked in CI (`tests/test_file_sizes.py`). `web/_calendar_view.py` is already 279 of 300. The draft has no file plan; the builder will hit the limit mid-build.
3. Coach notes going out of date. Copying an intent onto a ride changes its label, and the label is one of the things that marks a coach note out of date (`coach/_package.py:63-69`). Matching by hand on a past day, after a note exists, would flag that note as out of date. The draft does not say.
4. The coach does not see the plan. D2 §12 item 11 and D3 §7.2 say the ride package carries "the current plan and this week's sessions (from 2.2)" (`sports-science-reference.md:254`, `technical-design.md:407`). The draft has no coach change; M3 assumes it is there (`m3-coach-month.md:45`). Nobody owns it.
5. Garmin calendar items are a cut, not a delay. v1 showed workouts other apps put on Garmin Connect (`calendar.html:100-102`). The draft says they come in milestone 4 (line 16). But milestone 4 is Intervals.icu, which cannot read the Garmin calendar (`docs/reviews/workout-push-research.md`, "Scope cuts and decisions for JP", cut 1). So this feature goes away.
6. Unknowns from Intervals.icu that touch M2: whether it keeps the workout name on the Edge (automatic matching needs the exact name, draft line 61), and whether it carries every step kind (calories, heart rate below/above). Not checked by anyone.
7. Scores will be rare in M2. The score comes from the workout stored in the ride's FIT file (`sports-science-reference.md:279`). Until milestone 4, a ride has one only if JP built the same workout on Garmin by hand. Planned vs done will mostly show planned time against ridden time.
8. Planned time for untimed sessions. A session with a lap-press step shows "Open" (draft line 45); the planned total would then be short. Not covered.
9. `HANDOFF.md` item 4a says branch from `gemini/m1-diary`, which is merged and old. Should be the live branch.

## 5. Ready to build?

No. Close, and the v1 rules are carried correctly, but 4 technical fixes and 4 decisions for JP are needed first.

Technical fixes (no visible change), in order:
1. Add `source` (athlete or coach) to sessions and a table recording each plan change (what changed, from where), so M3 and M4 need no table changes.
2. Write the `calendar` interface (function list for `api.py`, under 150 lines) and a file split that keeps every file under 300 lines, including new `web` files beside `_calendar_view.py`.
3. Bring the docs into line in the same branch: D3 §1.1 and §2 (tables, goals owner, interface), `traceability.md` (`plan` to `calendar`, `connect` to `dispatch`), add `calendar` to `BUILT` in `tests/test_annex_constants.py` with v1's 9 tags listed as a deliberate difference.
4. Small corrections: goal field `by`; use `science.pct_of`; fix the v1 line numbers; `HANDOFF.md` 4a branches from the live branch.

Decisions for JP (each a proposal with my recommendation):
1. Planned time in totals (not in v1). Recommend yes, counting timed sessions only and saying "plus N open" when some are untimed.
2. Copying the plan's intent after a coach note exists. Recommend copy only while the ride has no note, so no note is marked out of date by a match.
3. Unmatch button. Recommend yes, leaving the ride's intent as it is (same as yesterday).
4. Garmin calendar items from other apps: dropped for good under Intervals.icu. Recommend accept the cut; add "keeps the workout name" and "carries calorie and heart-rate-below steps" to JP's planned Intervals.icu test before milestone 4.
Also, for D3: the coach gets the plan in its ride package in milestone 3, not 2 (no AI in M2).
