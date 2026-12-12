# Report: Progress & One-stop Activity mockups (Pre-Tuesday queue item 3)

Date: 12 Dec 2026 · Branch: `claude/project-thread-rtr81y` (docs only; no app code changed).

## What was done

Drafted both Tuesday product proposals from `docs/reports/m2-m3-drafts.md`, built clickable HTML mockups served locally (`http://localhost:8752/`) using live v2 `cyclotron/web/static/style.css` (with laptop / 390 px phone viewport toggle and interactive controls), verified both pages in the browser at laptop and phone widths, reviewed them live with JP, and recorded his decisions in the drafts:

1. **`docs/drafts/progress-page.md` (`5a72214`):**
   - Designed a calm, non-gamified top-level **Progress** page (`/progress`) promoting `Settings → What your rides show` (`cyclotron/web/_rider.py`, `templates/settings/rider.html`) out of Settings alongside **Active goals**, **Consistency & year to date**, **Recent wins**, and **21-duration Power records** (with clickable ride dates and Table/Curve toggle).
   - Verified zero new database tables are required (`athletes.coach_profile()`, `activities.list()`, `dataprofile.get()`, and Milestone 2 `calendar.api` once built).
   - Recorded JP's 12 Dec review decisions:
     - **Agreed:** add an optional numeric `target_value` box on metric goals plus three read-only figure histories (`/history/watts_at_set_hr`, `/history/best_5min`, `/history/best_20min`) so every metric goal opens a chart with a dotted `.ln-goal` target line.
     - **Agreed:** show a neutral `4-week riding` fallback (`rides`, `hours`, `active weeks`) before Milestone 2 or for unstructured riders instead of `0 / 0`.
     - **Left for Claude on Tuesday:** exact boundary between Home *For you* and Progress *Recent wins* (grouping & all-time vs 90-day rules), menu placement, and milestone order.

2. **`docs/drafts/one-stop-activity-page.md` (`a91e3bd`):**
   - Ported v1's approved two-column `activity_page.html` structure (5-across headline figures, Coach notes, Route map synced to Interactive chart, Stats/Zones/Power curve/Efforts/Laps/Sets tabs, right-column Your log & Devices) while adding v2's richer `analysis_bundles` data (v2 own NP, 21-duration power curve, Steady Z2 blocks with EF/decoupling, CP efforts & matches, ClimbPro + own climbs, durability, W′ lowest point) and stripping all Garmin estimates.
   - Verified `activities_items`, `activities_parts`, `activities_streams`, and `analysis_bundles` already store all required data — pure `web`-only milestone, zero DB migrations.
   - Recorded JP's 12 Dec review decisions:
     - **Agreed:** once read, collapse Coach notes to its headline summary + `Read full note & conversation` toggle so Map & Chart remain visible above the fold on laptop (auto-expanded when questions or Accept/Decline action cards are waiting).
     - **Confirmed:** keep all 5 display-only C.18 items out (`Shifting` tab, Rally power phase angles, running-dynamics colour ratings, device battery warnings, strength set volume & rest).
     - **Left for Claude on Tuesday:** map tile provider (zero-key dark OSM/CartoDB + offline fallback vs restoring MapTiler key in Settings), charting library choice (self-hosted Chart.js + Leaflet vs SVG), and milestone order.

3. **Clickable HTML mockups (local visual review only, kept out of git):**
   - Served at `http://localhost:8752/` from conversation scratch using live `cyclotron/web/static/style.css`, Open Sans fonts, and v2 SVG icons with fictional sample data (zero personal data).
   - Included Laptop / Phone (`390 px`) real-iframe viewport toggle, `With M2 plan` vs `Pre-M2 / unstructured` Progress toggle, `Coached` vs `Uncoached (log first)` Activity toggle, interactive Goal → Figure history pop-out with dotted target line, Route map synced to Chart cursor, Power/HR `W / W/kg / Zones` unit switches, sortable Efforts table, and full ARIA tab switching.

## Commits on `claude/project-thread-rtr81y` (docs only)

- `5a72214` — `docs: draft Progress page proposal after JP visual review [skip ci]`
- `a91e3bd` — `docs: draft one-stop Activity page proposal after JP visual review [skip ci]`
- This report and `docs/HANDOFF.md` update (queue item 3 ticked `[x]`, sections 5 and 7).

## Checks run and results

- **Docs only:** no Python, HTML, CSS, or migration files changed in `cyclotron-coach`, so `ruff` / `lint-imports` / `pytest` were not triggered by code edits.
- **Browser visual & interactive verification (`http://localhost:8752/`):** checked both mockups at Laptop (`1280×850`) and Phone (`390 px`) widths in the built-in browser. Result: 0 console errors, HTTP 200 on all assets (`/static/style.css`, Open Sans fonts, mockup pages), verified Figure history pop-out with dotted target line, Power records Table/Curve switch, Pre-M2 fallback, Route map zone colouring & legend, `W/kg` live headline/Stats/Laps switching, sortable Efforts table, all 5 Activity tabs, and Phone 2-col headlines / 3-col tab grid / log-first ordering with zero horizontal overflow. Fixed minor phone-frame vertical fit and narrow-laptop pop-out `max-width` spotted during verification.
- **Code & spec verification:** checked against `docs/reports/m2-m3-drafts.md`, `docs/d4/screens.md`, `docs/d2/v1-rules-carried.md` (Part B, C.18), `docs/d3/technical-design.md`, `.importlinter`, `cyclotron/activities/_store.py`, `cyclotron/analysis/_process.py`, `cyclotron/analysis/_cycling.py`, `cyclotron/analysis/_stored_fields.py`, `cyclotron/analysis/_session.py`, `cyclotron/athletes/_profile_clean.py`, `cyclotron/dataprofile/_parts.py`, `cyclotron/dataprofile/_more.py`, `cyclotron/web/_rider.py`, `cyclotron/web/_history.py`, `cyclotron/web/_activity.py`, `cyclotron/web/static/style.css`, and v1 `JRyds/cyclotron` `origin/main` (`app/templates/activity_page.html`, `_activity_tables.html`, `_card_coach_data.html`, `app/sport_display.py`, `app/activity_page.py`).

## Open items for Claude (Tuesday 15 Dec)

1. **Progress:** boundary between Home *For you* and Progress *Recent wins*, numeric `target_value` shape in `coach_profile` + series definition for `/history/{watts_at_set_hr,best_5min,best_20min}`, 6-item drawer + `/settings/rider` redirect, and roadmap placement.
2. **One-stop Activity:** map tile provider (zero-key dark OSM/CartoDB + offline fallback vs MapTiler key in Settings), charting library (self-hosted Chart.js + Leaflet vs SVG), and roadmap placement.
