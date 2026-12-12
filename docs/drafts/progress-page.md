# Proposal: Progress page (D4 addition for Tuesday review)

Draft by Gemini, 12 Dec 2026 (docs only — nothing built in app code). Updated after JP's visual review of the clickable mockup on 12 Dec 2026.
Markers: **(Y)** what JP asked for on 12 Dec (`docs/reports/m2-m3-drafts.md` §3); **(P)** Gemini proposal or refinement; **unknown** for decisions left open for Claude and JP on Tuesday 15 Dec.
Checked against: `docs/reports/m2-m3-drafts.md`, `docs/d4/screens.md`, `docs/d2/sports-science-reference.md` (§11, §13, §16), `docs/d2/v1-rules-carried.md` (Part B 3, C.12), `docs/d3/technical-design.md`, `cyclotron/web/_rider.py`, `cyclotron/web/_history.py`, `cyclotron/web/_sections.py`, `cyclotron/web/_profile.py`, `cyclotron/athletes/_profile_clean.py`, `cyclotron/dataprofile/api.py`, `cyclotron/web/static/style.css`, and v1 `JRyds/cyclotron` `origin/main` (`app/templates/_card_coach_data.html`).

---

## 1. Purpose and navigation

1. **(Y)** Give cyclists — especially newer or recreational riders like Sofia — one calm, factual place to see their goals, steady training rhythm, and recent real-world improvements, without cluttering Calendar or turning Home's *For you* into a noisy inbox.
2. **(Y)** No gamification: no streaks, badges, points, confetti, leaderboards, or red "missed target" guilt indicators. Every number comes directly from stored rides, weigh-ins, and planned sessions.
3. **(Y)** Promote the existing read-only rider data profile (`Settings → What your rides show`, `cyclotron/web/_rider.py` & `templates/settings/rider.html`) out of Settings into a top-level **Progress** page (`/progress`), alongside Goals, Consistency & Year to date, and Recent wins.
4. **(P)** Add **Progress** to the main slide-out menu (`base.html`) between **Calendar** and **Coach** (`Home, Activities, Calendar, Progress, Coach, Settings` — 6 flat rows, no sub-menu). Keep `/settings/rider` redirecting to `/progress#rider-data` (and remove `What your rides show` from Settings' nav list, leaving a one-line link in `Settings → Coach profile` so Settings stays strictly about configuration).

---

## 2. Page layout (built on v2 `style.css` / v1 Connect card & table patterns)

All sections use v2's existing wide shell (`main.wide`), `.gcard`, `.card-grid` / `.focus-cols`, `.panel`, `.activity-row`, `.table-scroll.wide`, `table.kv`, and pop-out Figure history (`data-pop` → `/history/<key>`). No new visual language.

### Section A — Active goals

5. **(Y)** Read directly from `athletes.coach_profile()` (`goals` section, `cyclotron/athletes/_profile_clean.py:116-129`) — single source of truth, no duplicate goal table. Includes a quiet `Edit goals` link to `/settings/profile#goals` in the section head.
6. **(Y)** Each goal renders as a `.gcard` in a responsive grid (2–3 across on laptop, 1–2 across on phone):
   - **Metric goal (`type = "metric"`):** Goal label & target (e.g. `FTP · Target 250 W` or `Watts at middle of Z2 · Target 195 W`), current stored value with inline unit (e.g. `238 W`), optional `by` date (`By 1 Jun 2027`), and a one-line neutral delta (`12 W to go` or `Reached`). Tapping opens the existing **Figure history pop-out** (`data-pop`) with a **dotted horizontal target line** (`.ln-goal`, already defined in `cyclotron/web/static/style.css:928`).
   - **Event goal (`type = "event"`):** Event name/target, date (`by`), and neutral countdown (`18 weeks away`), plus rider wording if set. Tapping jumps straight to that month on Calendar (`/calendar?view=month&date=<by>`).
   - **General goal (`type = "general"`):** Goal text in the athlete's own words and optional `by` date; non-clickable card (or opens `Settings → Coach profile#goals`).
   - **Empty state:** One calm line: *"No goals set yet. Add a goal in Coach profile."*

### Section B — Consistency & Year to date

7. **(Y)** One clean 3-card row on laptop (`.focus-cols`, stacking to 2+1 or 1-col on phone), zero gamification:
   - **4-week plan consistency:** When Milestone 2 (`calendar`) has planned sessions in the last 4 full Monday–Sunday weeks, shows `11 / 12` (with inline `sessions` unit) and footer `92% of planned · breaks excluded` (weeks overlapping a logged break or illness are excluded from both numerator and denominator, matching D2 §11).
   - **(Y) Graceful fallback before Milestone 2 or for unstructured riders:** If no planned sessions exist in the last 4 weeks, show **4-week riding** instead (e.g. `14 rides`, footer `16 h 20 min · 4 of 4 weeks active`) rather than a blank or misleading `0 / 0`. (Approved by JP, 12 Dec.)
   - **Year to date (Cycling):** Big headline distance (e.g. `2,418 km`) with footer `104 h 15 min · 24,860 m climbed · 82 rides` (derived from `activities.list(athlete_id, start=f"{year}-01-01")`, cycling default).
   - **All sports (Year to date) — or a sport filter:** Shows total training time across all sports (`138 h 40 min`) with a compact breakdown (`Cycling 104 h · Walking 21 h · Strength 13 h`), or a small segmented `Cycling | All sports` switch in the section head so multi-sport athletes see their whole year without extra cards. *(Mockup demonstrates the clean 3-card layout with Cycling YTD + All-sport time + 4-week consistency.)*

### Section C — Recent wins (quiet chronological log)

8. **(Y)** A single `.gcard` / `.panel` listing factual improvements from recent rides, newest first, each row tapping directly to `/activities/<id>` (`.activity-row`, same pattern as Home's *For you* / *Latest activities*). **No dismiss buttons, no badges, no confetti.**
9. **(Y)** Events eligible for Recent wins (computed from stored `activities`, `analysis_bundles`, and `trends`):
   - **New power records** across v2's 21 durations (`science.BEST_EFFORT_SECONDS`), noting whether it is an all-time or 90-day best.
   - **Aerobic wins:** best steady Z2 block Efficiency Factor (`z2_blocks.ef`), or lowest decoupling (`hr_drift_pct` < 5%) on a qualifying steady endurance ride (≥ 60 min).
   - **Durability win:** new best 20-minute (or 5-minute) power after ≥ 10 kJ/kg (`analysis_bundles.durability`).
   - **Ride milestones:** longest ride (time or distance) and biggest climb / most climbing in a ride (outdoor).
10. **(P) Noise control for beginners (feedback on raw per-duration listing):** A new cyclist (like Sofia in her first 6 weeks) will set records across 8–15 durations on a single ride; listing each duration separately would flood the card. Proposal:
    - **Group by ride:** collapse multiple wins from the same ride onto **one row** (e.g. *"10 Dec · Steady Z2 Endurance — New 20 min & 60 min power records (242 W, 206 W) · Best Z2 block EF (1.58)"*).
    - **Skip inaugural "first ride ever" records:** only show a win when it beats an earlier stored ride (after at least 2 rides exist for that measure), so day-one history import does not produce a wall of trivial records.
    - **Window & cap:** show the **last 90 days**, capped at **8 rows** with a collapsible `<details>` (`Show older`) if more exist.
    - **D4 Home *For you* overlap:** Today D4 (`docs/d4/screens.md:29`) puts *"New records: any of the 21 power durations. Also best block EF and best durability"* in Home *For you*. Moving the detailed log to **Progress → Recent wins** keeps Home *For you* strictly actionable (ready for coaching, coach replied, open checks, flags) — or Home *For you* can show at most one brief link (*"2 new wins from Thursday's ride → Progress"*). Flagged in §5 for Claude and JP.

### Section D — Power records (21 durations)

11. **(Y)** The 21-duration power records table from `dataprofile` (`cyclotron/web/templates/settings/rider.html:5-13`): `Duration`, `All time`, `90 days`, `6 weeks`, `Real effort?` (with v1/2.0.5 green `.ok` dot and `table-scroll wide`, no vertical scroll clipping).
12. **(P) Clickable record dates & optional power curve view:** `dataprofile._parts.records()` already stores `activity_id` on every record (`cyclotron/dataprofile/_parts.py:32`), but `rider.html` currently renders only plain text dates. Linking each record's date directly to `/activities/<activity_id>` makes the table immediately useful. Optionally include a compact toggle (`Table | Curve`) showing the 21-duration all-time vs 90-day vs 6-week power curve (using the same SVG/canvas curve pattern as the Activity page).

### Section E — What your rides show (the rest of the coach data profile)

13. **(Y)** Moves the remaining read-only sections from `Settings → What your rides show` (`cyclotron/web/templates/settings/rider.html:16-60`) onto Progress so everything the coach reads from rides lives in one place:
    - **Aerobic & Capacity** (side-by-side summary panels on laptop: steady rides in 6 weeks, watts at set HR, EF 6w vs prior 6w, median drift, Z2 block EF; FTP, tested CP/W′ vs CP from rides, Cycling VO2 max — tapping any metric opens its Figure history pop-out).
    - **Typical rides (last 6 weeks):** table by data-detected kind + indoor/outdoor (`Rides`, `Time`, `NP`, `IF`, `HR`).
    - **Load by week (last 6 weeks):** Monday–Sunday weekly `Hours`, `Load` (TRIMP), and `By type`.
    - **Usual recovery range (60 days):** 20th–80th percentile + latest for Resting HR, HRV, Sleep hours.
    - **Pedalling technique (Rally rides):** shown only when Rally rides exist (cadence, L/R balance, L/R PCO, standing %, and the 5-ride comparison note).
14. **(P) Progressive disclosure for beginners:** Keep **Aerobic & Capacity** visible directly below Power records, and place the deeper diagnostic tables (**Typical rides**, **Load by week**, **Recovery norms**, **Technique**) inside a clean `<details>` section (`More from what the coach reads`, or open on laptop / collapsed on phone) so newer riders aren't overwhelmed while JP has one-click access to the full coach data profile.

---

## 3. Data & architecture check (no new tables)

Checked against `cyclotron-coach` `.importlinter` and D3 (`docs/d3/technical-design.md`):
- `web` already imports `athletes`, `activities`, `analysis`, `trends`, `dataprofile`, and (from Milestone 2) `calendar` — all legal downward calls through `api.py`.
- **Zero new database tables needed:**
  - Goals: `athletes.coach_profile(athlete_id)["sections"]["goals"]`
  - YTD totals: `activities.list(athlete_id, start=f"{year}-01-01")`
  - Consistency: `calendar.api` (once M2 lands) + breaks from `trends` (graceful fallback to `activities.list()` before M2)
  - Data profile & records: `dataprofile.get(athlete_id, today)`
  - Recent wins: derived from stored `activities` + `analysis` + `dataprofile` (best computed once inside `dataprofile.refresh()` after sync so `/progress` does zero per-ride scanning on page load — no schema change needed because `dataprofile_days.profile_json` already holds the JSON blob!).

---

## 4. Decisions from JP's visual review (12 Dec) & open items for Claude (Tuesday 15 Dec)

1. **(Y) Metric goal target lines & missing Figure histories (JP agreed, 12 Dec):** Add an optional numeric `target_value` box alongside metric goals (so the dotted `.ln-goal` target line never breaks on free-text wording like `"around 250 W"`) and add the three missing read-only figure histories (`/history/watts_at_set_hr`, `/history/best_5min`, `/history/best_20min`, zero new tables) so every metric goal in Coach profile opens a working chart with a target line. Claude to confirm exact storage shape in `coach_profile` and 42-day vs per-ride series calculation.
2. **(Y) Consistency card pre-M2 / unstructured fallback (JP agreed, 12 Dec):** Show `4-week riding` (`rides`, `hours`, `active weeks`) when no planned sessions exist in the last 4 weeks.
3. **Unknown — Overlap with Home *For you* records (`docs/d4/screens.md:29`) & Recent wins scope:** JP asked to leave the exact boundary between Home *For you* and Progress *Recent wins* (including all-time vs 90-day record rules and grouping) for Claude to lead on Tuesday.
4. **Unknown — Menu order & Settings cleanup:** Confirm 6-item drawer (`Home, Activities, Calendar, Progress, Coach, Settings`) and removing `What your rides show` from Settings' section list (keeping `/settings/rider` as a redirect).
5. **Unknown — Milestone placement:** Claude and JP to decide whether **Progress** lands as a small standalone `web` + `dataprofile` release after Milestone 2 (once planned-session consistency exists) or earlier using the 4-week riding fallback first.
