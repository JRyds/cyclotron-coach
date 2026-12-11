# Milestone 1: Calendar as a diary — screens draft

Draft by Gemini, 11 Dec 2026 (`docs/gemini/task-m1-diary.md` Part A). Docs only; nothing built yet.
Source layout: v1 `JRyds/cyclotron` `origin/main` (`app/routes/calendar.py`, `app/calendar_view.py`, `app/templates/calendar.html`, `_cal_pop.html`, `calendar_pop.html`, `app/static/calendar.js`, `app/static/style.css`).
Every v2 module and `api.py` call below was checked against `cyclotron-coach` at commit `8a1fbea`. No new tables are needed.

---

## Navigation

1. Add **Calendar** (`/calendar`) to the main slide-out menu (`cyclotron/web/templates/base.html`) between **Activities** and **Coach**.

---

## Screen 1: Month view (`/calendar`, default; `/calendar?view=month&date=YYYY-MM-DD`)

1. **Top bar (`.cal-bar`, from v1 `calendar.html`):**
   - `Today` button (jumps to athlete's local today via `athletes.zone(athlete_id)`).
   - Previous / Next month buttons (`ui('prev')`, `ui('next')`), stepping back through all stored history to the earliest stored day (derived from `activities.list(athlete_id)` and `trends.series(athlete_id)`).
   - Month heading (e.g. `December 2026`).
   - `Week | Month` segmented view switcher.
2. **Filter by Category (`details.cal-filter`, from v1 `calendar.html`):**
   - `Calendar` group: **Health** (toggles morning health + weigh-in on day cells).
   - `Activities` group: one checkbox per sport present in the shown period (`activities.list(athlete_id, start, end)`), matching v1's sport naming (`Cycling`, `Running`, `Walking`, `Hiking`, `Swimming`, `Strength`, plus any other sport).
   - Filter choices kept in the browser session (`request.session`), as in v1.
3. **7-column Monday–Sunday calendar grid (`.cal.cal-month`, from v1 `calendar.html` & `style.css`):**
   - Covers whole weeks from the Monday on or before the 1st to the Sunday on or after the last day; out-of-month days dimmed (`.cal-out`), today highlighted (`.cal-today`).
   - **Day header:** Day number; tapping the day opens the **Day pop-up** (Screen 3) — see Open choices #1 below.
   - **Activity cards (`.cal-item.sport-<style>`):** From `activities.list(athlete_id, start, end)` (non-hidden) plus `analysis.bundle(athlete_id, activity_id)` for cycling `np_w`:
     - Sport icon (`sport_icon`), title (`name` or sport name), duration (`timer_s`), and for cycling rides **NP** (`np_w` W).
     - Tapping an activity card opens `/activities/<id>` directly.
   - **Day's health figures:**
     - Resting HR (`resting_hr` bpm), overnight HRV (`hrv_overnight_ms` ms), and sleep (`sleep_s` in hours) from `health.days(athlete_id, start, end)`.
     - Weight (`value` kg, latest weigh-in of that day) from `athletes.history(athlete_id, "weight")` (note: in v2, weigh-ins live in `athletes_values`, not `health_days`; `web` already imports `athletes.api`).
     - Shown compactly on the cell (proposed: v1's `.cal-weigh` row when weighed + one compact morning-health line `RHR · HRV · Sleep` when any reading exists) so Month cells stay readable on laptop and phone.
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
2. **Each day column** shows the same items as Month view with more room:
   - Activity cards: sport icon, title, distance (when present), time, and **NP** for cycling rides (or average HR for non-cycling activities when present, from `activities.list` `avg_hr`). Tapping opens `/activities/<id>`.
   - Morning health figures (`health.days`) and weigh-in (`athletes.history(..., "weight")`) displayed clearly per day (resting HR, HRV, sleep, weight).
   - Tapping the day opens the **Day pop-up** (Screen 3).
3. **Week Totals footer (`.cal-totals`):** Same sport selector and totals (**Activities**, **Distance**, **Time**; no Calories) for that 7-day week. No `Weekly Totals` checkbox.

---

## Screen 3: Day pop-up (`/calendar/day/YYYY-MM-DD`)

1. **Shell & behaviour (from v1 `_cal_pop.html`, `calendar_pop.html`, `calendar.js`):**
   - Works as its own full page (`calendar_pop.html`) without JavaScript, and opens as an overlay dialog (`.cal-backdrop` + `.cal-pop`) over the calendar via `calendar.js` (`?part=1`, Escape key, backdrop click, close button, focus trap).
2. **Heading (`.pop-head`):** Full date (e.g. `Thursday 11 December 2026`) and Close button returning to the calendar view/date it was opened from.
3. **Morning health & weigh-in (`.pop-facts`):**
   - From `health.days(athlete_id, day, day)`: Resting HR (bpm), Overnight HRV (ms), Sleep (h:mm), plus Overnight avg HR (bpm), Breathing rate (brpm), and Steps when stored.
   - From `athletes.history(athlete_id, "weight")`: Weight (kg) for that day when weighed.
   - Missing readings shown as `—` (never zero, never Garmin estimates).
4. **Daily load snapshot (proposed, optional — see Open choices #2):**
   - From `trends.day(athlete_id, day)`: Day TRIMP, Fitness, Fatigue, Form (stored numbers only, no recalculation).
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

## Open choices & unknowns for JP

1. **Tapping a day in Month view:** In v1, tapping the day number jumped to Week view (and there was no day pop-up). Proposal: tapping the day number/header opens the **Day pop-up**, while the `Week | Month` button in the top bar switches to Week view. Confirm if you prefer that, or prefer v1's click-number-to-Week with a separate click target for the Day pop-up.
2. **Load snapshot in the Day pop-up:** Proposal: include stored TRIMP, Fitness, Fatigue, and Form from `trends.day()` in the Day pop-up alongside morning health. Confirm if you want them shown or prefer health + activities only.
3. **Training breaks on the calendar:** `trends.breaks()` already holds marked break/illness days. Proposal: leave out of Milestone 1 to keep cells clean, or show a subtle tag on break days — your choice.
4. **Compact health display on Month cells:** Showing 4 metrics (`RHR`, `HRV`, `Sleep`, `Weight`) on narrow Month cells can crowd mobile screens (**unknown** how tight it looks with real 7-day data until tested on phone width in Part B). Proposal: compact single morning-health line + weigh-in row on Month cells, full breakdown in Week view and Day pop-up.
