# Milestone 1: Calendar as a diary — screens draft

Draft by Gemini, 11 Dec 2026 (`docs/gemini/task-m1-diary.md` Part A). Updated after JP's decisions on the open choices.
Source layout: v1 `JRyds/cyclotron` `origin/main` (`app/routes/calendar.py`, `app/calendar_view.py`, `app/templates/calendar.html`, `_cal_pop.html`, `calendar_pop.html`, `app/static/calendar.js`, `app/static/style.css`). v2's `cyclotron/web/static/style.css` already carries v1's `.cal-*` and `.cal-pop` rules, and `cyclotron/web/static/popout.js` provides v1's overlay dialog (`a[data-pop]` + `?part=1`).
Every v2 module and `api.py` call below was checked against `cyclotron-coach` at commit `8a1fbea`. No new tables are needed.

---

## Navigation

1. Add **Calendar** (`/calendar`) to the main slide-out menu (`cyclotron/web/templates/base.html`) between **Activities** and **Coach**.

---

## Screen 1: Month view (`/calendar`, default; `/calendar?view=month&date=YYYY-MM-DD`)

1. **Top bar (`.cal-bar`, from v1 `calendar.html`):**
   - `Today` button (jumps to athlete's local today via `athletes.zone(athlete_id)`).
   - Previous / Next month buttons (`ui('prev')`, `ui('next')`): `Prev` stops at the month of the earliest stored activity or health reading (`activities.list(athlete_id)`, `health.days(...)`, `athletes.history(..., "weight")`); `Next` stops at the current month (Milestone 1 is past/present diary only).
   - Month heading (e.g. `December 2026`).
   - `Week | Month` segmented view switcher.
2. **Filter by Category (`details.cal-filter`, from v1 `calendar.html`):**
   - `Calendar` group: **Daily load** (toggles same-line TRIMP badge in the day header) and **Weigh-ins** (toggles weigh-in cards).
   - `Activities` group: one checkbox per sport present in the shown period (`activities.list(athlete_id, start, end)`), matching v1's sport naming (`Cycling`, `Running`, `Walking`, `Hiking`, `Swimming`, `Strength`, plus any other sport).
   - Filter choices kept in the browser session (`request.session`), as in v1.
3. **7-column Monday–Sunday calendar grid (`.cal.cal-month`, from v1 `calendar.html` & `style.css`):**
   - Covers whole weeks from the Monday on or before the 1st to the Sunday on or after the last day; out-of-month days dimmed (`.cal-out`), today highlighted (`.cal-today`).
   - **Day header:** Day number on the left; on days with `trimp > 0` (from `trends.series`), a compact dark badge with the cyan load icon and semibold TRIMP number on the right (same line; hidden on phone width to prevent wrapping). Clicking the date or TRIMP badge opens the **Day pop-up** (Screen 3).
   - **Weigh-in card (`.cal-item.cal-weigh`):** Scale icon + `XX.X kg` on one line (no `"Weigh-in"` word); tapping opens the **Day pop-up**.
   - **Activity cards (`.cal-item.sport-<style>`):** From `activities.list(athlete_id, start, end)` (non-hidden) plus `analysis.bundle(athlete_id, activity_id)` for cycling `np_w`:
     - Consistent icon + figures layout across both Month and Week: sport icon, **distance** (when present) and **time** (`timer_s`), plus **watts** (`np_w` W, no `NP` prefix) for cycling rides (or avg HR when no distance/power). Activity titles omitted from grid cards (shown on hover tooltip, inside the Day pop-up, and on `/activities/<id>`).
     - Tapping an activity card opens `/activities/<id>` directly.
   - **Morning health (`resting_hr`, `hrv_overnight_ms`, `sleep_s`):** Removed from grid cells after JP's real-data review to keep rest days clean and training rhythm clear; shown in full inside the **Day pop-up**.
4. **Weekly Totals column (`.cal-week-totals`, optional, on by default in Month view as in v1):**
   - One summary box beside each week row: **Distance** (km) and **Time** (`h:mm:ss`) summed over that week's activities (filtered by the Totals sport dropdown).
   - **No Garmin Calories** (omitted per v2 rules).
5. **Month Totals footer (`.cal-totals`, from v1 `calendar.html`):**
   - Sport selector (`All Activities` + each sport present in the month's own days).
   - Totals counted over the month's own days only: **Activities** (count), **Distance** (km), **Time** (`h:mm:ss`). **No Garmin Calories.**
   - `Weekly Totals` tick box (toggles the per-week column, saved in browser session as in v1).

---

## Screen 2: Week view (`/calendar?view=week&date=YYYY-MM-DD`)

1. Carried from v1 (`calendar.html` with `.cal-week`): same top bar, same Filter by Category, and same 7-day Monday–Sunday layout as a single tall row.
2. **Each day column** uses the exact same consistent card layout as Month view (same-line TRIMP badge in the day header, 1-line weigh-in card, icon + figures activity cards with full titles in the Day pop-up and hover tooltip).
3. **Week Totals footer (`.cal-totals`):** Same sport selector and totals (**Activities**, **Distance**, **Time**; no Calories) for that 7-day week. No `Weekly Totals` checkbox.

---

## Screen 3: Day pop-up (`/calendar/day/YYYY-MM-DD`)

1. **Shell & behaviour (from v1 `_cal_pop.html`, `calendar_pop.html`, and v2 `popout.js`):**
   - Works as its own full page (`calendar_pop.html`) without JavaScript, and opens as an overlay dialog (`.cal-backdrop` + `.cal-pop`) over the calendar via `popout.js` (`a[data-pop]`, `?part=1`, Escape key, backdrop click, browser Back, close button, focus trap).
2. **Heading (`.pop-head`):** Full date (e.g. `Thursday 11 December 2026`) and Close button returning to the calendar view/date it was opened from.
3. **Morning health & weigh-in (`.pop-facts`):**
   - From `health.days(athlete_id, day, day)`: Resting HR (bpm), Overnight HRV (ms), Sleep (h:mm), plus Overnight avg HR (bpm), Breathing rate (brpm), and Steps when stored.
   - From `athletes.history(athlete_id, "weight")`: Weight (kg) for that day when weighed.
   - Missing readings shown as `—` (never zero, never Garmin estimates).
4. **Daily load snapshot:**
   - From `trends.day(athlete_id, day)`: Day TRIMP, Fitness, Fatigue, Form (stored numbers only, no recalculation). Shown in the Day pop-up only, not on Month cells.
5. **Activities that day:**
   - From `activities.list(athlete_id, day, day)` + `analysis.bundle(athlete_id, activity_id)`: each activity with sport icon, title, time, distance (if present), NP (W, for rides), avg HR (bpm, if present), and a link to `/activities/<id>` (`Open activity`).
   - Empty state when no activities were recorded that day: plain line ("No activities recorded.").
6. **Read-only in Milestone 1:** No Add, Edit, Reschedule, Remove, or Note buttons (those come in Milestone 2).

---

## What differs from v1 and why

1. **Planned sessions, workout chooser panel, drag-and-drop, Connect external workouts, calendar notes (`calendar_note.html`), and `+` Add menu are left out of Milestone 1:** Milestone 1 is a read-only diary of stored history; planned sessions and editing arrive in Milestone 2.
2. **Dated goals on calendar cells are left out of Milestone 1:** v2 has no `calendar_goals` table yet (arrives in Milestone 2).
3. **Garmin Calories removed from Week and Month totals:** v2 does not display Garmin's calorie estimate (`docs/d3/technical-design.md` §3, `cyclotron/web/_rows.py:18`).
4. **Daily health figures (resting HR, HRV, sleep) and cycling NP added:** v1's calendar only showed weigh-ins and activity distance/time; Milestone 1 adds the day's stored health readings and NP on ride cards per JP's brief (11 Dec).
5. **Day pop-up replaces v1's session/note pop-up content:** v1's `_cal_pop.html` opened for a single planned session, Connect workout, or note. Milestone 1 reuses the exact `.cal-pop` / `calendar_pop.html` / `calendar.js` dialog shell to show one day's full diary (health + activities).

---

## v2 data mapping & read helpers check

- `activities.list(athlete_id, start, end)` — already exists; returns `id`, `sport`, `sub_sport`, `indoor`, `name`, `local_date`, `timer_s`, `distance_m`, `ascent_m`, `avg_hr`, `work_s`.
- `analysis.bundle(athlete_id, activity_id)` — already exists; supplies cycling `np_w`. (Note: for a month of many rides, calling `bundle()` per ride works; if it feels slow, a tiny read-only `analysis.np_map(athlete_id, ids)` helper can be added in its own commit per Part B.2.)
- `health.days(athlete_id, start, end)` — already exists; returns `resting_hr`, `hrv_overnight_ms`, `sleep_s`, `overnight_hr`, `breathing_brpm`, `steps`.
- `athletes.history(athlete_id, "weight")` — already exists; returns dated weigh-ins (filtered to the displayed date range). Note: `docs/HANDOFF.md` §6 lists `activities`, `health`, `trends`, `analysis`; weight in v2 lives in `athletes`, which `web` already imports on Home and Settings (allowed by `.importlinter`).
- `trends.day(athlete_id, day)` and `trends.series(athlete_id)` — already exist; supply daily TRIMP/fitness/fatigue/form and earliest stored day.
- **No new database tables or migrations needed.**

---

## Decisions agreed with JP (11 Dec 2026)

1. **Tapping a day in Month view:** Tapping the day number opens the **Day pop-up**; `Week | Month` in the top bar switches views.
2. **Load snapshot:** Included in the **Day pop-up only** (not on Month cells).
3. **Training breaks:** **Left off the calendar** (activity and coaching focus; coach handles break conversations).
4. **Grid cleanup after JP's live data check:** Morning health (`RHR`, `HRV`, `Sleep`) moved exclusively into the **Day pop-up** so rest days stay clean; days with training load show a compact `[load icon] <TRIMP>` badge on the same line as the date; weigh-ins show `[scale] XX.X kg` on one line without `"Weigh-in"`; activity titles dropped from Month & Week grid cards so both views stay clean and consistent; cycling light-cycle icon cropped to `195 -753 570 570` (Option B, natural proportions, ~91% fill) to match other sport icons.
5. **Activity card details:** Icon + distance & time (`42.3 km  1:24:10`, or time alone when no distance), plus power in watts (`215 W`, no `NP` prefix) for cycling rides with power. Day pop-up shows full activity names and labels power `Normalised Power`.
6. **Date stepping bounds:** `Prev` stops at the earliest stored month/week; `Next` stops at the current month/week.
