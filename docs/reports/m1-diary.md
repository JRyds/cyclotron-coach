# Report: Milestone 1 — Calendar as a diary (`gemini/m1-diary`)

Date: 11 Dec 2026
Branch: `gemini/m1-diary` (branched from `claude/project-thread-rtr81y` at `7cd5c8e`, pushed to origin, held for Claude's Tuesday review).
Spec: `docs/drafts/m1-diary-screens.md` (updated with JP's decisions before coding).

## What was done

1. **Month and Week views (`/calendar`):**
   - Ported v1's calendar markup, filters, and totals to `cyclotron/web/_calendar_view.py`, `cyclotron/web/_calendar.py`, and `cyclotron/web/templates/calendar.html`.
   - Added **Calendar** (`/calendar`) to the slide-out menu (`cyclotron/web/templates/base.html`) between **Activities** and **Coach**, and registered `_calendar.router` in `cyclotron/web/_app.py`.
   - Reused v1's existing `.cal-*` and `.cal-pop` styles in `cyclotron/web/static/style.css` (adding only minimal rules for disabled date bounds, morning health card, tabular power line, non-wrapping metric parts, and Day pop-up layout).
   - Displays stored activities (sport icon, title, distance & time, plus power in watts without `NP` prefix for rides; tapping opens `/activities/<id>`), morning health (`RHR`, `HRV`, `Sleep` compactly on Month cells and labelled in Week view), and weigh-ins (half-up rounded).
   - Omitted Garmin Calories from Weekly Totals and Month/Week Totals; omitted training breaks per JP's decision.
   - Bounded `Prev` at the earliest stored activity/health/weigh-in period and `Next` at the current period.
   - Kept `Filter by Category` (`Health` + sports in period) and `Weekly Totals` toggle in `request.session`.
2. **Day pop-up (`/calendar/day/YYYY-MM-DD`):**
   - Reused v2's existing `cyclotron/web/static/popout.js` (`a[data-pop]` + `?part=1`) and v1's `.cal-pop` dialog shell (`_cal_day_pop.html` and full-page fallback `calendar_day.html`).
   - Tapping a day number (or health/weigh-in card) opens the day's stored Morning health (including Overnight avg HR, Breathing rate, and Steps when stored; `—` when missing), Daily load snapshot (`Day TRIMP`, `Fitness`, `Fatigue`, `Form` from `trends.day()`), and that day's activities (with `Normalised Power:` for rides and `Avg HR:` when present).
3. **Architecture & boundaries:**
   - All code lives in `cyclotron/web/`. Reads only through `activities`, `analysis`, `athletes`, `health`, `science`, and `trends` `api.py`.
   - **No new database tables, migrations, or new `api.py` functions were needed.** No AI calls.

## Commits on `gemini/m1-diary`

- `b799274` — Add Month and Week diary calendar views
- `9624595` — Add Day pop-up view and overlay for diary calendar
- `4fe80b4` — Add tests for Milestone 1 diary calendar
- `39fc719` — Keep calendar card metrics intact when narrow cells wrap

(Docs-only commit on `claude/project-thread-rtr81y`: `7cd5c8e` — Record JP's agreed choices for Milestone 1 diary screens.)

## Checks run and results

- `ruff format .` — clean
- `ruff check .` — `All checks passed!`
- `lint-imports` — **6 kept, 0 broken** (214 files, 651 dependencies)
- `pytest -q cyclotron/web/tests/test_calendar.py tests/test_file_sizes.py` — **8 passed** (all new Python and template files <= 300 lines)
- `pytest -q` (full suite on Windows) — **245 passed, 2 failed**: both failures (`test_home_sections_hide_and_show_and_history_steps_through_dates`, `test_history_opens_as_a_pop_out_part`) are a pre-existing Windows-only `ValueError: Invalid format string` on `%-d` in `cyclotron/web/_history.py:125` (also failed identically on baseline `claude/project-thread-rtr81y`; works on Linux). All new calendar dates avoid `%-d` and pass on both Windows and Linux.
- **Browser click-through (rule 16)** on a local seeded copy (ride + run + morning health + weigh-in + trends):
  - **Laptop (`1440x900`):** login, menu order, Month view, Prev/Next bounds, Day pop-up overlay & close, Week view, ride link to `/activities/1`, Filter by Category hide/restore — all passed with **0 JS console errors and 0 HTTP errors**. Caught mid-value wrapping on `7h 25m` and orphan `·` on narrow 8-column Month cells; fixed in `39fc719`.
  - **Phone (`390x844`):** Month view collapses cleanly to icon-only cards with 2-letter weekdays, no Weekly Totals column, and zero horizontal overflow; tapping a day opens the full-screen Day pop-up with full activity text visible.

## Open / awaiting JP's check

1. **Test copy running on JP's laptop:** `http://localhost:8750/` (and LAN `http://192.168.1.31:8750/`) with its own isolated data folder outside the repo.
2. **Real busy-day density:** JP to check how Month cells look with his real multi-activity days (ride + walk/run + health + weigh-in) once loaded with a backup or Garmin sync.
3. **Top-bar `Week` button from a past month:** Matches v1 `_week_anchor` (opens today's week if viewing the current month, else the 1st week of the shown month). Easy to change if JP prefers it to track the last-viewed date.
4. **Pre-existing Windows test failure:** `cyclotron/web/_history.py:125` uses `%-d`; left untouched as out of scope for Milestone 1.
