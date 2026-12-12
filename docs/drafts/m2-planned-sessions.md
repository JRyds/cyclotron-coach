# Milestone 2: Planned sessions — draft for JP to correct

Draft by Gemini, 12 Dec 2026 (`docs/gemini/task-m2-m3-drafts.md`, docs only — nothing built).
Markers: **(Y)** what JP asked or agreed on 11–12 Dec; **(P)** Gemini proposal; **unknown** for gaps left open for JP and Claude.
Source layout (rule 11): v1 `JRyds/cyclotron` `origin/main` at commit `1237691` (`app/templates/calendar.html`, `_cal_pop.html`, `calendar_pop.html`, `calendar_note.html`, `workouts.html`, `workout.html`, `workout_edit.html`, `workout_delete.html`, `_step_chart.html`, `app/static/calendar.js`, `app/static/builder.js`, `app/plan.py`, `app/workouts.py`, `app/migrations/0021_workouts_to_connect.sql`, `0022_calendar_notes.sql`), building on Milestone 1 (`docs/drafts/m1-diary-screens.md`).
Rules checked against: `docs/d2/v1-rules-carried.md` (annex C.5.10, C.17.1–2, E.24, E.25), `docs/d2/sports-science-reference.md` (§5, §14), `docs/d3/technical-design.md` (§1.1–1.2, §2, §10), `docs/d4/screens.md`, and `.importlinter`.

---

## 1. Scope and architecture

1. **(Y)** Milestone 2 covers cycling planned sessions backed by reusable workouts in the Workout Library (even a plain steady ride is a 1-step workout, ready for Milestone 4's push to the Edge). Non-cycling reminders (runs, strength, travel, busy days) use Calendar Notes.
2. **(Y)** Calendar stays focused on schedule, diary, and week/month totals — no YTD totals, plan consistency widgets, or records cluttering the grid (those belong to the separate Progress page proposal in `docs/reports/m2-m3-drafts.md`).
3. **(P)** All planning and workout tables live in the reserved `calendar` vertical slice (`.importlinter`, D3 §1.1–1.2, §2): `calendar_workouts`, `calendar_workout_versions`, `calendar_workout_steps`, `calendar_workout_targets`, `calendar_sessions`, `calendar_matches`, `calendar_notes` (all `STRICT`, with `athlete_id`). `calendar` sits above `activities`, `analysis`, `athletes`, and `science`, and below `coach`, `sync`, and `web`.
4. **(P)** Every session change writes a replacement row (`replaces_id` / `replaced_utc`, v1 `0021_workouts_to_connect.sql`) and raises a version so Milestone 4 (`dispatch`) can later diff what changed without altering `calendar`.
5. **(P)** No Garmin Connect / Intervals.icu delivery UI or external Connect calendar items (`connect_calendar_items`) in Milestone 2; those arrive in Milestone 4 (`dispatch`). No AI calls in Milestone 2.

---

## 2. Calendar changes (building on Milestone 1, layout from v1 `calendar.html`)

6. **(Y)** Keep the main slide-out menu at 5 items (`Home, Activities, Calendar, Coach, Settings`). Add a **Workouts** button in the Calendar top bar (`.cal-bar`) linking to `/workouts`, mirroring the `calendar` vertical slice (D3 §1.1, D4 menu).
7. **(Y)** Open the `Next` button in Month and Week views to future dates (v1 range 2000–2100); `Prev` continues to stop at the earliest stored activity, health reading, weigh-in, or planned session.
8. **(Y)** **Filter by Category (`details.cal-filter`, from v1 `calendar.html` and `calendar_view.py:26`):** add **Workouts** (toggles unmatched planned sessions), **Goals**, and **Notes** under the `Calendar` group alongside Milestone 1's `Daily load` and `Weigh-ins`. Filter state stays in `request.session`.
9. **(Y)** **Per-day `+` Add menu (`.cal-add`, from v1 `calendar.html:70-77`):** each day cell gets a `+` menu in its header with two options:
   - **Workout** — opens v1's Workout Library side panel (`.chooser`) for that day, letting the athlete schedule a workout with one click or drag any workout onto a day today or later.
   - **Note** — opens `/calendar/add/note?date=YYYY-MM-DD` (layout from v1 `calendar_note.html`: Title, Note, Date).
10. **(Y)** **Calendar Notes (`.cal-note`, from v1 `0022_calendar_notes.sql`):** dated local notes (title required, note text optional, date; not sent to Garmin). Editing writes a replacement row; deleting marks `replaced_utc`. Tapping a note opens its pop-up (`Edit`, `Delete`).
11. **(Y)** **Dated Goals (`.cal-goal`, from v1 `calendar.html:89-91`):** goals with a `by_date` are read directly from `athletes.coach_profile()` (`goals` section) and displayed on their date — single source of truth, no duplicate goal table or form in Milestone 2.

---

## 3. Adding, moving, editing, and removing future sessions

12. **(Y)** **Adding a session:** either via a day's `+ → Workout` chooser panel (click `Schedule`, or drag a library workout onto any day `>= today`) or via the `Add to Calendar on <date>` form on `/workouts/<id>` (v1 `workout.html:24-31`).
13. **(Y)** **Moving a session:** drag a future/today unmatched session card onto another day `>= today` (`calendar.js`, `data-drop="1"`), or pick a new date in the Session pop-up's `Reschedule to` form (`_cal_pop.html:69-76`, works without JavaScript).
14. **(Y)** **Matched sessions cannot move** (annex E.25, v1 `plan.py:125-126`): once matched to a ride, the session stays on the ride's day.
15. **(Y)** **Editing a workout (versioned, annex E.25 & v1 `plan.py:154-181`):** saving an edit creates a new workout version (`version_no + 1`). Current unmatched sessions of that workout dated **today or later** automatically move to the new version; **past and matched sessions keep the version and name they were planned with**.
16. **(Y)** **Removing a session / deleting a workout (annex E.25 & v1 `plan.py:138-143, 196-209`):** removing a session marks it replaced (`replaced_utc`) while keeping history. Deleting a workout from `/workouts` removes its unmatched sessions from **today onward** and preserves past and matched sessions intact.

---

## 4. Planned vs done per day

17. **(Y)** **Unmatched planned session card on the grid (`.cal-session`, magenta from v1 `calendar.html:99-100`):** displays cycling icon, workout name, and planned duration (or `"Open"` when any step is untimed). If `local_date < today` and unmatched, shows a `Missed` badge (computed from the date, never stored — annex E.25). Tapping opens the **Session pop-up** (`_cal_pop.html` over the calendar via `popout.js`).
18. **(Y)** **Matched planned session card on the grid (merged card, v1 `calendar.html:96-98`):** merges the planned session and its completed ride into one cycling card showing the **planned workout name**, ride figures (distance, time, ride watts as in Milestone 1), and the **workout execution score** (e.g. `84%`) or ERG completion % when present (`analysis.bundle()`). Tapping opens the Session pop-up with `Open activity` and `Open workout`.
19. **(Y)** **Unmatched completed rides:** remain Milestone 1 activity cards opening `/activities/<id>` directly.
20. **(Y)** **Day pop-up (`/calendar/day/YYYY-MM-DD`, extending Milestone 1 `_cal_day_pop.html`):** adds a **Planned vs done** section listing each planned session for that day alongside its status:
    - `Planned` (today or future, unmatched): workout name, planned duration, link to Session pop-up / workout, and quick match when a ride exists on today.
    - `Done` (matched): planned workout name and planned duration beside actual ride time, distance, Normalised Power, execution score (when present), and `Open activity`.
    - `Missed` (past, unmatched): workout name, planned duration, and 1-tap `Match a ride from that day` when an unmatched cycling ride exists on that date.
    Also lists any Calendar Notes and Dated Goals on that day above or beside Morning health, Daily load, and Activities.
21. **(Y)** **Week and Month Totals (`.cal-week-totals`, `.cal-totals`):** keep Milestone 1's completed totals (Activities, Distance, Time; no Garmin Calories) and show **Planned time** beside completed time whenever the week or month includes planned cycling sessions (e.g. `Time: 4:10 (5:00 planned)`).

---

## 5. Matching rides to planned sessions (annex C.5.10 and E.25)

22. **(Y)** **Automatic matching (annex E.25, v1 `plan.py:227-259`):** runs via `calendar.api.match(athlete_id)` when `sync` imports a ride and when a session is scheduled. Rules:
    - Cycling rides only (`sport = 'cycling'`).
    - Exact `local_date` match AND exact workout name match (`activities_items.workout_name == workout_version.name`, non-empty).
    - Oldest ride first (`start_utc`), strictly 1-to-1; earliest planned session (`id`) wins a tie.
23. **(Y)** **Manual matching on today AND past days (fixing a v1 UI gap):** v1's `_cal_pop.html:47-55` only offered `Match a ride from that day` after a session became `Missed` (the next day). Because Milestone 4 (pushing workouts to the Edge) is not built yet, rides recorded during Milestone 2 will rarely carry CycloTron's `workout_name` in their FIT file. Offer 1-tap **Match a ride from that day** in the Session pop-up (and Day pop-up) on **today as well as past days** whenever at least one unmatched cycling ride exists on that date. Same-day, cycling-only, strictly 1-to-1 (annex E.25).
24. **(Y)** **Copying intent on match (annex C.5.10 adapted to JP's 11 Dec v2 intent model):** when an untagged ride (`activities_input.label IS NULL`) is matched (automatically or by hand) to a planned session, `calendar` calls `activities.api.set_input(athlete_id, activity_id, label=...)` to copy the planned workout's intent onto the ride. If the athlete already set an intent on the ride, the athlete's choice is preserved (D2 §5, annex C.5.10).
25. **(P)** **Unmatch by hand:** allow unmatching a hand-matched session from its Session pop-up in case the wrong ride was chosen on a two-ride day. (Note: **unknown** whether unmatching should clear an auto-copied intent or leave it; proposal is to leave any athlete-edited intent untouched and clear only if untouched.)

---

## 6. What a workout and session hold (annex C.17.1–2, E.24; v1 `workouts.py`, `workout_edit.html`, `builder.js`)

26. **(Y)** **Workout metadata:**
    - `name`: free text, 1–80 characters (v1 `workouts.NAME_MAX = 80`), no rigid code format required.
    - `notes`: optional text, up to 512 characters (`NOTES_MAX = 512`).
    - `intent` (v2 replacement for v1's `tag`): optional choice from v2's intent list (`Easy`, `Steady`, `Hard`) and the 6 D2 §10 tests (`20-minute test`, `5-minute test`, `8-minute test`, `Ramp test`, `Critical power test`, `Progression test`) from `cyclotron/activities/_input.py`. Chosen so Milestone 2 stays aligned with JP's 11 Dec activity model; stored as one column on the workout version so it can be expanded later if JP wants finer workout tags.
    - `source`: `'athlete'` or `'coach'` (prepares for Milestone 3).
27. **(Y)** **Steps and repeats (annex E.24, v1 `workouts.py:30-78`):**
    - Ordered steps with up to **one level of Repeat** (`2–99` times; optional `Skip Last Recover` valid only when the repeat's last inner step is `recover` or `rest`; repeat rows have no target or note).
    - **Step types:** `Warm up` (`warmup`), `Bike` (`active`), `Recover` (`recover`), `Rest` (`rest` — no target allowed), `Cool down` (`cooldown`), `Other` (`other`).
    - **Duration kinds:** `Time` (`1–86,399 s`), `Distance` (`1–42,949,672 m`), `Lap Button Press` (`lap_press`), `Calories` (`1–4,294,967,295 kcal`), `Heart Rate Below` / `Heart Rate Above` (`50–100%` of max HR), `Power Below` / `Power Above` (`30–300%` of FTP).
    - **Step note:** optional, up to 200 characters (`NOTE_MAX = 200`).
28. **(Y)** **Targets stored as % only (annex C.17.1, E.24):**
    - Primary target + optional Secondary target (secondary requires primary and must be from a different family: `power`, `hr`, `cadence`, `speed`).
    - Target kinds: `No Target` (`open`), `Power Zone` (Z1–Z7), `Custom Power` (**30–300% of FTP**), `Heart Rate Zone` (Z1–Z5), `Custom Heart Rate` (**50–100% of max HR**), `Bike Cadence` (`1–255 rpm`), `Speed` (`km/h`, low > 0 and low ≤ high).
    - **Live watts and bpm display:** percentages and zones convert half-up (`((figure * pct * 2 + 100) // 200)`) from today's FTP and max HR (`athletes.values_on()`) when rendered and live as typed in `builder.js`. Stored targets stay in %, so future workouts automatically follow FTP and max HR changes. Garmin zone numbers are never sent (annex C.17.1; Z7 ceiling of 2,000 W applies on export in Milestone 4, annex C.17.3).
29. **(Y)** **Non-ERG 3-minute rule (annex C.17.2, E.24):** when the athlete's ERG setting is off or unknown (`athletes.settings_on()`), timed `Bike` (`active`) steps with a power or HR target (primary or secondary) must be **at least 3 minutes (`180 s`)**.
30. **(Y)** **Workout Library & Builder pages (layout from v1 `workouts.html`, `workout.html`, `workout_edit.html`, `workout_delete.html`, `_step_chart.html`, `builder.js`):**
    - `/workouts`: table of non-deleted workouts (Name, Duration, Edited, Created, `Schedule`, `Duplicate`, `Delete`, plus `Create a Workout`).
    - `/workouts/<id>`: step chart (`_step_chart.html`, untimed steps drawn 5 min wide per `CHART_OPEN_S = 300`), step cards showing % and today's watts/bpm, notes, `Add to Calendar on <date>` form, `Edit Workout`, `Duplicate`, `Delete Workout`. *(No `Download` `.fit` button in Milestone 2 unless `fit.api.write_workout()` is pulled forward from Milestone 4 / D3 §1.1.)*
    - `/workouts/new` and `/workouts/<id>/edit`: v1's single-form step editor (`workout_edit.html`) with `builder.js` hiding unused fields and updating watts/bpm beside each `%` input; works fully without JavaScript.
    - `/workouts/<id>/delete`: confirmation listing which upcoming sessions (`>= today`, unmatched) will be removed from the calendar while past/matched sessions stay intact.

---

## 7. Open items and unknowns for Claude and JP

1. **Unknown — Unmatching a hand-matched session:** v1 `plan.py` had no unmatch flow. Confirm whether Milestone 2 should include an `Unmatch` button in the Session pop-up (and whether unmatching reverts an auto-copied intent).
2. **Unknown — `.fit` workout download button in Milestone 2:** D3 §1.1 places `fit.api.write_workout()` in Release 2.3 (Milestone 4). Leaving the `Download` button off `/workouts/<id>` until Milestone 4 keeps Milestone 2 strictly in `calendar` + `web`; confirm if JP wants USB `.fit` download earlier.
3. **Unknown — Deleting a workout referenced by a past coach action card (Milestone 3 interplay):** soft-deleting (`deleted_utc`) already preserves `calendar_workout_versions` rows for past sessions and historical coach cards; Claude to confirm foreign-key / soft-delete rules when designing `calendar` migrations.
