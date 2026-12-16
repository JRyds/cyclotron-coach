# Milestone 2: Planned sessions — revised and agreed by JP, 16 Dec 2026 (not built)

Draft by Gemini, 12 Dec 2026 (`docs/gemini/task-m2-m3-drafts.md`). Revised by Claude on 16 Dec 2026 after the Opus review in `docs/reviews/m2-planned-sessions-review-16-dec.md`; JP said "GO" on 16 Dec. Docs only — nothing built.
Markers: **(Y)** what JP asked or agreed on 11–16 Dec; **(P)** proposal, not yet confirmed by JP; **unknown** for gaps left open. Sections 8–13 are new on 16 Dec: JP's four decisions, the tables, the `calendar` interface, the file plan, the test instruction and the Intervals.icu test.
v1 line numbers were re-checked on 16 Dec against v1 `main` at `1237691` (see section 14); a line number is where the code stood on that commit.
Source layout (rule 11): v1 `JRyds/cyclotron` `origin/main` at commit `1237691` (`app/templates/calendar.html`, `_cal_pop.html`, `calendar_pop.html`, `calendar_note.html`, `workouts.html`, `workout.html`, `workout_edit.html`, `workout_delete.html`, `_step_chart.html`, `app/static/calendar.js`, `app/static/builder.js`, `app/plan.py`, `app/workouts.py`, `app/migrations/0021_workouts_to_connect.sql`, `0022_calendar_notes.sql`), building on Milestone 1 (`docs/drafts/m1-diary-screens.md`).
Rules checked against: `docs/d2/v1-rules-carried.md` (annex C.5.10, C.17.1–2, E.24, E.25), `docs/d2/sports-science-reference.md` (§5, §14), `docs/d3/technical-design.md` (§1.1–1.2, §2, §10), `docs/d4/screens.md`, and `.importlinter`.

---

## 1. Scope and architecture

1. **(Y)** Milestone 2 covers cycling planned sessions backed by reusable workouts in the Workout Library (even a plain steady ride is a 1-step workout, ready for Milestone 4's push to the Edge). Non-cycling reminders (runs, strength, travel, busy days) use Calendar Notes.
2. **(Y)** Calendar stays focused on schedule, diary, and week/month totals — no YTD totals, plan consistency widgets, or records cluttering the grid (those belong to the separate Progress page proposal in `docs/reports/m2-m3-drafts.md`).
3. **(P)** All planning and workout tables live in the reserved `calendar` vertical slice (`.importlinter`, D3 §1.1–1.2, §2): eight tables, listed with their columns in section 9 (`calendar_workouts`, `calendar_workout_versions`, `calendar_workout_steps`, `calendar_workout_targets`, `calendar_sessions`, `calendar_matches`, `calendar_notes`, `calendar_changes`; all `STRICT`, all with `athlete_id`). `calendar` sits above `activities`, `analysis`, `athletes`, and `science`, and below `coach`, `sync`, and `web`.
4. **(P)** Every session change writes a replacement row (`replaces_id` / `replaced_utc`, v1 `0021_workouts_to_connect.sql:139-152`) and carries `source` (`athlete` or `coach`), as v1's sessions did (`0021_workouts_to_connect.sql:144`). Each accepted plan change is also recorded in `calendar_changes` (what changed, from where; section 9), so Milestone 4 (`dispatch`) can later see what changed and Milestone 3 can write coach changes without altering any table.
5. **(Y, JP 16 Dec)** No Garmin Connect / Intervals.icu delivery UI in Milestone 2; that is Milestone 4 (`dispatch`). Workouts that other apps put on the Garmin calendar (v1's `connect_calendar_items`, `calendar.html:100-102`) are **not shown, now or in Milestone 4**: decision 4 in section 8. No AI calls in Milestone 2.

---

## 2. Calendar changes (building on Milestone 1, layout from v1 `calendar.html`)

6. **(Y)** Keep the main slide-out menu at 5 items (`Home, Activities, Calendar, Coach, Settings`). Add a **Workouts** button in the Calendar top bar (`.cal-bar`) linking to `/workouts`. (D4's menu line "Plan joins in 2.2", `docs/d4/screens.md:20`, is out of date: the Calendar link already replaced it in the built menu, `cyclotron/web/templates/base.html:31-35`.)
7. **(Y)** Open the `Next` button in Month and Week views to future dates (v1 range 2000–2100); `Prev` continues to stop at the earliest stored activity, health reading, weigh-in, or planned session.
8. **(Y)** **Filter by Category (`details.cal-filter`, from v1 `calendar.html:22-45` and `calendar_view.py:26`):** add **Workouts** (toggles unmatched planned sessions), **Goals**, and **Notes** under the `Calendar` group alongside Milestone 1's `Daily load` and `Weigh-ins`. Filter state stays in `request.session`.
9. **(Y)** **Per-day `+` Add menu (`.cal-add`, from v1 `calendar.html:67-74`):** each day cell gets a `+` menu in its header with two options:
   - **Workout** — opens v1's Workout Library side panel (`.chooser`) for that day, letting the athlete schedule a workout with one click or drag any workout onto a day today or later.
   - **Note** — opens `/calendar/add/note?date=YYYY-MM-DD` (layout from v1 `calendar_note.html`: Title, Note, Date).
10. **(Y)** **Calendar Notes (`.cal-note`, from v1 `0022_calendar_notes.sql`):** dated local notes (title required, note text optional, date; not sent to Garmin). Editing writes a replacement row; deleting marks `replaced_utc`. Tapping a note opens its pop-up (`Edit`, `Delete`).
11. **(Y)** **Dated Goals (`.cal-goal`, from v1 `calendar.html:87-88`):** goals with a date (the field is `by`, `cyclotron/athletes/_profile_clean.py:125`) are read directly from `athletes.coach_profile()` (`goals` section) and displayed on their date — single source of truth, no duplicate goal table or form in Milestone 2. `athletes` owns goals; D3 is changed to say so (section 12).

---

## 3. Adding, moving, editing, and removing future sessions

12. **(Y)** **Adding a session:** either via a day's `+ → Workout` chooser panel (click `Schedule`, or drag a library workout onto any day `>= today`) or via the `Add to Calendar on <date>` form on `/workouts/<id>` (v1 `workout.html:24-31`).
13. **(Y)** **Moving a session:** drag a future/today unmatched session card onto another day `>= today` (`calendar.js`, `data-drop="1"`), or pick a new date in the Session pop-up's `Reschedule to` form (`_cal_pop.html:64-72`, works without JavaScript).
14. **(Y)** **Matched sessions cannot move** (annex E.25, v1 `plan.py:122-123`): once matched to a ride, the session stays on the ride's day.
15. **(Y)** **Editing a workout (versioned, annex E.25 & v1 `plan.py:151-179`):** saving an edit creates a new workout version (`version_no + 1`). Current unmatched sessions of that workout dated **today or later** automatically move to the new version; **past and matched sessions keep the version and name they were planned with**.
16. **(Y)** **Removing a session / deleting a workout (annex E.25 & v1 `plan.py:135-141, 193-209`):** removing a session marks it replaced (`replaced_utc`) while keeping history. Deleting a workout from `/workouts` removes its unmatched sessions from **today onward** and preserves past and matched sessions intact.

---

## 4. Planned vs done per day

17. **(Y)** **Unmatched planned session card on the grid (`.cal-session`, magenta from v1 `calendar.html:97`):** displays cycling icon, workout name, and planned duration (or `"Open"` when any step is untimed). If `local_date < today` and unmatched, shows a `Missed` badge (computed from the date, never stored — annex E.25). Tapping opens the **Session pop-up** (`_cal_pop.html` over the calendar via `popout.js`).
18. **(Y)** **Matched planned session card on the grid (merged card, v1 `calendar.html:93-95`):** merges the planned session and its completed ride into one cycling card showing the **planned workout name**, ride figures (distance, time, ride watts as in Milestone 1), and the **workout execution score** (e.g. `84%`) or ERG completion % when present (`analysis.bundle()`). Tapping opens the Session pop-up with `Open activity` and `Open workout`.
19. **(Y)** **Unmatched completed rides:** remain Milestone 1 activity cards opening `/activities/<id>` directly.
20. **(Y)** **Day pop-up (`/calendar/day/YYYY-MM-DD`, extending Milestone 1 `_cal_day_pop.html`):** adds a **Planned vs done** section listing each planned session for that day alongside its status:
    - `Planned` (today or future, unmatched): workout name, planned duration, link to Session pop-up / workout, and quick match when a ride exists on today.
    - `Done` (matched): planned workout name and planned duration beside actual ride time, distance, Normalised Power, execution score (when present), and `Open activity`.
    - `Missed` (past, unmatched): workout name, planned duration, and 1-tap `Match a ride from that day` when an unmatched cycling ride exists on that date.
    Also lists any Calendar Notes and Dated Goals on that day above or beside Morning health, Daily load, and Activities.
21. **(Y)** **Week and Month Totals (`.cal-week-totals`, `.cal-totals`):** keep Milestone 1's completed totals (Activities, Distance, Time; no Garmin Calories) and show **Planned time** beside completed time whenever the week or month includes planned cycling sessions (e.g. `Time: 4:10 (5:00 planned)`). **Decision 1 (JP, 16 Dec): planned time is the sum of each planned session's timed intervals.** For a workout with a lap-button step, only the steps that have a duration are counted, so the total is approximate; there is no "plus N open" note. v1 had no planned total (`app/calendar_view.py`), so this is new in v2.

---

## 5. Matching rides to planned sessions (annex C.5.10 and E.25)

22. **(Y)** **Automatic matching (annex E.25, v1 `plan.py:224-257`):** runs via `calendar.api.match(athlete_id)` when `sync` imports a ride and when a session is scheduled. Rules:
    - Cycling rides only (`sport = 'cycling'`).
    - Exact `local_date` match AND exact workout name match (`activities_items.workout_name == workout_version.name`, non-empty).
    - Oldest ride first (`start_utc`), strictly 1-to-1; earliest planned session (`id`) wins a tie.
23. **(Y)** **Manual matching on today AND past days (fixing a v1 UI gap):** v1's `_cal_pop.html:41-52` only offered `Match a ride from that day` after a session became `Missed` (the next day). Because Milestone 4 (pushing workouts to the Edge) is not built yet, rides recorded during Milestone 2 will rarely carry CycloTron's `workout_name` in their FIT file. Offer 1-tap **Match a ride from that day** in the Session pop-up (and Day pop-up) on **today as well as past days** whenever at least one unmatched cycling ride exists on that date. Same-day, cycling-only, strictly 1-to-1 (annex E.25).
24. **(Y)** **Copying intent on match (annex C.5.10, v1 `plan.py:212-221`, adapted to JP's 11 Dec v2 intent model):** when a ride with no intent (`activities_input.label IS NULL`) is matched (automatically or by hand) to a planned session, `calendar` calls `activities.api.set_input(athlete_id, activity_id, label=...)` to copy the planned workout's intent onto the ride. If the athlete already set an intent on the ride, the athlete's choice is preserved (D2 §5, annex C.5.10). **Decision 2 (JP, 16 Dec): the intent is also copied only while the ride has no coach note.** Reason: the ride's label is one of the things that marks a coach note out of date (`cyclotron/coach/_package.py:63-69`), so a match made after the note was written must not mark it out of date. The coach-note check is explained in section 10.
25. **(Y, JP 16 Dec)** **Unmatch by hand:** a matched session has an **Unmatch** button in its Session pop-up (for the wrong ride chosen on a two-ride day). **Decision 3: unmatching leaves the ride's intent as it is.** The session goes back to unmatched (and shows Missed if its day is past).

---

## 6. What a workout and session hold (annex C.17.1–2, E.24; v1 `workouts.py`, `workout_edit.html`, `builder.js`)

26. **(Y)** **Workout metadata:**
    - `name`: free text, 1–80 characters (v1 `workouts.NAME_MAX = 80`), no rigid code format required.
    - `notes`: optional text, up to 512 characters (`NOTES_MAX = 512`).
    - `intent` (v2 replacement for v1's `tag`): optional choice from v2's intent list (`Unstructured`, `Easy`, `Steady`, `Hard`) and the 6 D2 §10 tests (`20-minute test`, `5-minute test`, `8-minute test`, `Ramp test`, `Critical power test`, `Progression test`) from `cyclotron/activities/_input.py`. Chosen so Milestone 2 stays aligned with JP's 11 Dec activity model; stored as one column on the workout version so it can be expanded later if JP wants finer workout tags.
    - `source`: `'athlete'` or `'coach'` (prepares for Milestone 3). The same `source` is also kept on each planned session (section 9), because a coach-written session can use a workout the athlete wrote and the other way round.
    - **Intent list (16 Dec):** the workout intent list is the same as the ride intent row JP agreed on 11 Dec (`Unstructured`, `Easy`, `Steady`, `Hard`, then the tests; `cyclotron/activities/_input.py:12-27`), so a match can copy any of them onto a ride. The earlier version of this draft left `Unstructured` out; that is reversed.
27. **(Y)** **Steps and repeats (annex E.24, v1 `workouts.py:30-78`; v1's 9 workout tags, `workouts.py:80-81`, are replaced by the intent list, see section 11):**
    - Ordered steps with up to **one level of Repeat** (`2–99` times; optional `Skip Last Recover` valid only when the repeat's last inner step is `recover` or `rest`; repeat rows have no target or note).
    - **Step types:** `Warm up` (`warmup`), `Bike` (`active`), `Recover` (`recover`), `Rest` (`rest` — no target allowed), `Cool down` (`cooldown`), `Other` (`other`).
    - **Duration kinds:** `Time` (`1–86,399 s`), `Distance` (`1–42,949,672 m`), `Lap Button Press` (`lap_press`), `Calories` (`1–4,294,967,295 kcal`), `Heart Rate Below` / `Heart Rate Above` (`50–100%` of max HR), `Power Below` / `Power Above` (`30–300%` of FTP).
    - **Step note:** optional, up to 200 characters (`NOTE_MAX = 200`).
28. **(Y)** **Targets stored as % only (annex C.17.1, E.24):**
    - Primary target + optional Secondary target (secondary requires primary and must be from a different family: `power`, `hr`, `cadence`, `speed`).
    - Target kinds: `No Target` (`open`), `Power Zone` (Z1–Z7), `Custom Power` (**30–300% of FTP**), `Heart Rate Zone` (Z1–Z5), `Custom Heart Rate` (**50–100% of max HR**), `Bike Cadence` (`1–255 rpm`), `Speed` (`km/h`, low > 0 and low ≤ high).
    - **Live watts and bpm display:** percentages and zones convert half-up with `science.pct_of(figure, pct)` (`cyclotron/science/_zones.py:37-39`, which calls `half_up`; the build never writes its own formula) from today's FTP and max HR (`athletes.values_on()`) when rendered and live as typed in `builder.js`. Stored targets stay in %, so future workouts automatically follow FTP and max HR changes. Garmin zone numbers are never sent (annex C.17.1; Z7 ceiling of 2,000 W applies on export in Milestone 4, annex C.17.3).
29. **(Y)** **Non-ERG 3-minute rule (annex C.17.2, E.24):** when the athlete's ERG setting is off or unknown (`athletes.settings_on()`), timed `Bike` (`active`) steps with a power or HR target (primary or secondary) must be **at least 3 minutes (`180 s`)**.
30. **(Y)** **Workout Library & Builder pages (layout from v1 `workouts.html`, `workout.html`, `workout_edit.html`, `workout_delete.html`, `_step_chart.html`, `builder.js`; the "Add to Calendar on" form is `workout.html:23-31`):**
    - `/workouts`: table of non-deleted workouts (Name, Duration, Edited, Created, `Schedule`, `Duplicate`, `Delete`, plus `Create a Workout`).
    - `/workouts/<id>`: step chart (`_step_chart.html`, untimed steps drawn 5 min wide per `CHART_OPEN_S = 300`), step cards showing % and today's watts/bpm, notes, `Add to Calendar on <date>` form, `Edit Workout`, `Duplicate`, `Delete Workout`. *(No `Download` `.fit` button in Milestone 2 unless `fit.api.write_workout()` is pulled forward from Milestone 4 / D3 §1.1.)*
    - `/workouts/new` and `/workouts/<id>/edit`: v1's single-form step editor (`workout_edit.html`) with `builder.js` hiding unused fields and updating watts/bpm beside each `%` input; works fully without JavaScript.
    - `/workouts/<id>/delete`: confirmation listing which upcoming sessions (`>= today`, unmatched) will be removed from the calendar while past/matched sessions stay intact.

---

## 7. Open items and unknowns

1. ~~Unmatching a hand-matched session~~ — decided: yes, intent left as it is (decision 3, section 8).
2. **Unknown — `.fit` workout download button in Milestone 2:** D3 §1.1 places `fit.api.write_workout()` in Release 2.3 (Milestone 4). Leaving the `Download` button off `/workouts/<id>` until Milestone 4 keeps Milestone 2 strictly in `calendar` + `web`; confirm if JP wants USB `.fit` download earlier. (v1's pop-up had a Download link, `_cal_pop.html:75`.)
3. **Unknown — Deleting a workout referenced by a past coach action card (Milestone 3 interplay):** soft-deleting (`deleted_utc`) already preserves `calendar_workout_versions` rows for past sessions and historical coach cards (the design in section 9 keeps them). Not tested against a real coach card until Milestone 3.
4. **Unknown — which `coach.api` function says that a ride has a coach note** (needed for decision 2). `coach/api.py` exports `thread()`, `thread_id()` and `what_the_coach_saw()`; none is named as a yes/no check. The build looks for one; if it needs a new `coach.api` function, that is a small interface addition and goes in the build report.
5. **Unknown — scores will be rare until Milestone 4.** The workout score comes from the workout stored in the ride's FIT file (`docs/d2/sports-science-reference.md:277-279`). Until Milestone 4 a ride has one only if JP built the same workout on Garmin by hand, so "Planned vs done" will mostly show planned time against ridden time (Opus review, section 4 item 7).

---


## 8. JP's decisions, 16 Dec 2026

Made after the Opus review (`docs/reviews/m2-planned-sessions-review-16-dec.md`, section 5). JP said "GO" on 16 Dec 2026 to the four proposals as the coordinator wrote them.

1. **Planned time in the Calendar week and month totals.** It is the sum of each planned session's timed intervals. For a workout with a lap-button step, only the steps that have a duration count, so the total is approximate. No "plus N open" note. (Item 21.)
2. **Copy the plan's intent onto a ride only while the ride has no coach note.** A match made after a coach note exists leaves the ride's label alone, so the note is not marked out of date. (Item 24.)
3. **Unmatch button** in the Session pop-up. It leaves the ride's intent as it is. (Item 25.)
4. **Accept dropping workouts that other apps put on the Garmin calendar.** Milestone 4 uses Intervals.icu, which cannot read the Garmin calendar (`docs/reviews/workout-push-research.md`, "Scope cuts and decisions for JP", cut 1, line 48). So v1's "Garmin Connect" calendar items (`calendar.html:100-102`) go away for good. The two checks in section 13 are added to JP's Intervals.icu test planned before Milestone 4.

Also for D3: **the coach gets the plan in its ride package in Milestone 3, not Milestone 2** (no AI call is added in Milestone 2). D3 section 7.2 is changed to say so (section 12).

## 9. Tables (proposed; no visible change)

All tables are in `cyclotron/calendar/migrations/`, named `calendar_<name>`, `STRICT`. **Every table carries `athlete_id INTEGER NOT NULL`, including the child tables for versions, steps and targets.** `tests/test_athlete_tables_carry_athlete_id` (in `tests/test_tables.py`) requires it for every table not on its `SHARED` list; v1's child tables had none (`0021_workouts_to_connect.sql:38-92`). Column names are a starting point from v1's `0021` and `0022` migrations; what must be kept is what each table records.

| Table | What it holds (columns) | From v1 |
|---|---|---|
| `calendar_workouts` | id, athlete_id, created_utc, deleted_utc | `workouts` (`0021:7-13`) |
| `calendar_workout_versions` | id, athlete_id, workout_id, version_no, name (1-80), notes (≤512), intent (v2 intent or test key, or NULL), source (`athlete`/`coach`), created_utc; never updated | `workout_versions` (`0021:18-28`), `tag` becomes `intent` |
| `calendar_workout_steps` | athlete_id, workout_version_id, step_no, step_type, duration_kind, duration_s / duration_m / duration_kcal / duration_pct, repeat_from_step, repeat_count, skip_last_recover, note | `workout_steps_new` (`0021:38-52`) |
| `calendar_workout_targets` | athlete_id, workout_version_id, step_no, slot (primary/secondary), kind, zone, low_pct, high_pct, low_rpm, high_rpm, low_kmh, high_kmh | `workout_step_targets` (`0021:78-92`) |
| `calendar_sessions` | id, athlete_id, local_date, workout_version_id, **source (`athlete`/`coach`)**, replaces_id, created_utc, replaced_utc | `planned_sessions` (`0021:139-152`) |
| `calendar_matches` | session_id (one ride per session), athlete_id, activity_id (one session per ride), matched_by (`name`/`hand`), matched_utc | `session_matches` (`0021:166-171`); a row is deleted on Unmatch |
| `calendar_notes` | id, athlete_id, local_date, title, note, replaces_id, created_utc, replaced_utc | `calendar_notes` (`0022_calendar_notes.sql:8-16`) |
| `calendar_changes` (**new**) | id, athlete_id, session_id, change (`added`/`moved`/`changed`/`removed`), source (`athlete`/`coach`: who asked for it), via (`calendar`/`workout`/`delete`/`coach_card`: where from), coach_action_id (a plain number, no foreign key, empty until Milestone 3), from_date, to_date, from_version_id, to_version_id, created_utc | none: new for Milestones 3 and 4 |

Why the two new things: Milestone 3's draft needs each session to say who placed it and a record of each accepted plan change (`docs/drafts/m3-coach-month.md` items 8, 13; "records a new calendar version", item 8). `calendar_changes` is that record. Milestone 4's `dispatch` reads it (and the session rows) to find what to send, move or remove, so `calendar` never calls `dispatch` (D3 section 1.1). `coach_action_id` has no foreign key because `calendar` sits below `coach` and may not name `coach`'s tables (`tests/test_tables.py::test_no_module_names_another_modules_table`). A soft-deleted workout keeps its version rows, so old sessions and old coach cards still read.

## 10. The `calendar` interface (function list for `calendar/api.py`)

`api.py` only imports and re-lists; the work lives in the private files of section 11. Limit: 150 lines (`tests/test_file_sizes.py`); an estimate for 24 names with a docstring line each is about 90 lines. Every function takes `athlete_id` first, as the other modules do. Names are a proposal; the groups are the contract.

| Group | Functions (arguments, returns) |
|---|---|
| Workouts | `save_workout(athlete_id, workout_id, draft, source="athlete", today)` checks, then writes a new version, moves today-and-later unmatched sessions to it, records `calendar_changes`; returns the workout id or a list of problems · `check_workout(draft, erg_on)` returns problems only (Milestone 3 reuses it before showing a coach card) · `workouts(athlete_id)` · `workout(athlete_id, workout_id)` · `duplicate_workout(...)` · `delete_workout(athlete_id, workout_id, today)` removes today-and-later unmatched sessions |
| Figures | `workout_figures(athlete_id, version, day)` gives each % target as watts and bpm through `science.pct_of` with `athletes.values_on()` · `planned_seconds(version)` is the sum of the timed steps (decision 1) |
| Sessions | `schedule(athlete_id, workout_id, day, today, source="athlete")` · `move(athlete_id, session_id, day, today, source="athlete")` · `remove(athlete_id, session_id, today, source="athlete")` · `sessions(athlete_id, start, end, today)` with ride, Missed state and planned seconds · `session(athlete_id, session_id, today)` |
| Matching | `match(athlete_id, noted=frozenset())` automatic, by day and exact name · `match_by_hand(athlete_id, session_id, activity_id, noted=frozenset())` · `unmatch(athlete_id, session_id)` · `rides_to_match(athlete_id, day)` |
| Notes | `add_note(...)` · `edit_note(...)` · `delete_note(...)` · `notes(athlete_id, start, end)` · `note(athlete_id, note_id)` |
| For later milestones | `changes(athlete_id, after_id)` reads `calendar_changes` (for `dispatch` in Milestone 4) · Milestone 3 adds `accept(athlete_id, changes, source="coach", coach_action_id)` that writes sessions and `calendar_changes` in one step |

Points to settle in the build:

1. **Layering and decision 2.** `calendar` is below `coach`, so it cannot ask `coach` whether a ride has a note. The caller (`sync` for automatic matching, `web` for matching by hand; both are above `calendar`) passes `noted`, the set of activity ids that have a coach note. How the caller learns this is unknown (section 7, item 4).
2. **D3's `current()`, `propose()`, `accept()`, `match()`** become the table above: `current()` is `sessions()`; `propose()` is not built in Milestone 2 (the coach proposes through an action card in Milestone 3); `accept()` arrives in Milestone 3.
3. **Goals** are not in this interface: `athletes.coach_profile()` owns them (item 11).
4. **Python name:** the package is `cyclotron.calendar`. Inside it, imports are written in full (`cyclotron.platform`, not a bare `calendar`), so the standard library's `calendar` is not hidden. Unchecked; the build confirms by running the checks.

## 11. Files and sizes (estimates)

The limit is 300 lines per `.py` or `.html` file and 150 for `api.py` (`tests/test_file_sizes.py`; it also covers tests and tools, but not `.js`). **Every projected size below is an estimate, not a measurement.** For scale, v1's code for this is `workouts.py` 748 lines, `plan.py` 418, `routes/calendar.py` 534, `routes/workouts.py` 642, `calendar_view.py` 314 (measured on `1237691`), so each v1 file splits into 3 to 5 here.

**`cyclotron/calendar/`**

| File | Purpose | Est. lines |
|---|---|---|
| `api.py` | the interface in section 10, nothing else | 90 |
| `_limits.py` | v1's constants (`workouts.py:30-78`): step types, duration kinds, target kinds, ranges | 90 |
| `_check_steps.py` | step and repeat rules, the 3-minute rule | 200 |
| `_check_targets.py` | target kinds, families, % ranges, zones | 150 |
| `_workout_store.py` | save, read, versions, duplicate, delete | 250 |
| `_sessions.py` | schedule, move, remove, move to a new version | 220 |
| `_matching.py` | automatic and hand matching, Unmatch, intent copy | 160 |
| `_view.py` | sessions for a date range with ride, Missed, planned seconds | 150 |
| `_changes.py` | write and read `calendar_changes` | 70 |
| `_notes.py` | calendar notes | 90 |
| `migrations/0001_calendar.sql` | the eight tables | 130 |
| `tests/` | one file per private file, each under 300 | 8 files |

**`cyclotron/web/` (new beside `_calendar.py` 196 and `_calendar_view.py` 279, both measured on 16 Dec)**

| File | Purpose | Est. lines |
|---|---|---|
| `_calendar_plan.py` | planned cards, Missed state, planned vs done list, planned totals | 220 |
| `_calendar_sessions.py` | routes: add, move, remove, match, Unmatch, Session pop-up | 230 |
| `_calendar_notes.py` | note routes | 100 |
| `_workouts.py` | `/workouts` library, view, delete, duplicate | 230 |
| `_workout_form.py` | reads the builder form into a draft | 200 |
| `_workout_chart.py` | step chart data and watts/bpm text | 140 |
| templates | `_cal_pop.html`, `_cal_chooser.html`, `calendar_note.html`, `workouts.html`, `workout.html`, `workout_edit.html` (v1's is 205), `workout_delete.html`, `_step_chart.html` | each under 250 |
| `static/builder.js`, `calendar.js` | v1's, ported | v1: 29 and 95 |

**Rule for the build:** `_calendar_view.py` stays at 279 lines and gets nothing more added; planned items go in `_calendar_plan.py`. `calendar.html` (112) and `_cal_day_pop.html` (55) grow with planned items and notes, and the build checks them against 300.

## 12. Docs changed with this draft (16 Dec)

1. **D3 `docs/d3/technical-design.md`:** section 1.1 row for `calendar` (what it owns: goals stay in `athletes`; phases and weeks are not stored in Milestone 2; the interface of section 10) and `dispatch` (reads `calendar_changes`); section 2 `calendar` table list (the eight tables of section 9); section 7.2 item 3 (the plan reaches the coach's package in Milestone 3, not Milestone 2); section 10 (2.1 to 2.3), the 2.2 bullet.
2. **`docs/d3/traceability.md`:** module `plan` becomes `calendar` and `connect` becomes `dispatch`, with test paths `cyclotron/calendar/tests/...` and `cyclotron/dispatch/tests/...`. The Part D table is produced by `tools/traceability.py` from the annex; the build re-runs it. The edited rows are listed in the pull request.
3. **`docs/HANDOFF.md`** queue items 4a and 4b: branch from the live branch `claude/project-thread-rtr81y` (not `gemini/m1-diary`, which is merged).
4. **`docs/TRACKER.md`:** this draft is revised and agreed by JP on 16 Dec, not built.
5. **`docs/d4/screens.md` menu line:** "Plan joins in 2.2" is out of date (the Calendar link is already in the menu). Noted in item 6 above; D4 is left as JP agreed it unless JP says to change it.

**Instruction for the build: `tests/test_annex_constants.py`.** This file is not edited in this docs branch. When the build adds the `calendar` module, it must: (1) add `"calendar"` to `BUILT` (the set at the top of the file; the docstring says "holds the 14 modules below at release 2.0", so the number is updated); (2) add one `DIFFERENT` entry for v1's workout tags: `("workouts.py", "TAG_GROUPS")` and `("workouts.py", "TAGS")`, reason "JP 11 Dec: the nine workout tags are replaced by the intent list and the six D2 tests (`activities` INTENTS and TESTS)". The traceability rows for these two are at `docs/d3/traceability.md:636-637` before the module rename. v1's 9 tags are 7 training tags and 2 tests (`activity_log.py:21-40`). (3) Run the test: every other Part D constant of `workouts.py` (the rows at `traceability.md:618-641` before the rename) must then exist in `calendar` with v1's value, or get its own `DIFFERENT` line with a reason. Whether any other constant differs is unknown until the test runs.

## 13. Intervals.icu test before Milestone 4

JP plans to build a workout in Intervals.icu with absolute watts and bpm and look at what reaches his Edge (`docs/HANDOFF.md` milestone 4). Two checks are added to that test (decision 4):

1. **The workout name stays the same on the Edge.** Automatic matching needs the ride's workout name to equal the planned workout's name exactly (item 22). Unknown until tested.
2. **Calorie and heart-rate-below steps come through** (duration kinds `calories` and `hr_below`; also `hr_above`, `power_below`, `power_above` if JP wants to try them). Unknown until tested.

## 14. v1 line numbers, corrected on 16 Dec 2026

Re-read against v1 `main` at `1237691`. The rules cited were right; only the numbers moved.

| What | Draft said | Now |
|---|---|---|
| Constants (`workouts.py`) | 30-78 | 30-78 (unchanged); tags 80-81; `CHART_OPEN_S` 442 |
| Matched session cannot move (`plan.py`) | 125-126 | 122-123 |
| Edit moves later sessions (`plan.py`) | 154-181 | 151-179 |
| Remove session (`plan.py`) | 138-143 | 135-141 |
| Delete workout (`plan.py`) | 196-209 | 193-209 |
| Intent copy `_take_tag` (`plan.py`) | not cited | 212-221 |
| Automatic matching (`plan.py`) | 227-259 | 224-257 |
| Match form after Missed (`_cal_pop.html`) | 47-55 | 41-52 |
| Reschedule form (`_cal_pop.html`) | 69-76 | 64-72 |
| Add menu (`calendar.html`) | 70-77 | 67-74 |
| Goals (`calendar.html`) | 89-91 | 87-88 |
| Merged ride card, session card (`calendar.html`) | 96-98, 99-100 | 93-95, 97 |
| Other-app calendar items (`calendar.html`) | not cited | 100-102 |
| Add to Calendar form (`workout.html`) | 24-31 | 23-31 |
