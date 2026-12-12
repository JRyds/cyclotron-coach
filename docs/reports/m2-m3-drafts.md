# Report: Milestones 2 and 3 drafts (`docs/gemini/task-m2-m3-drafts.md`)

Date: 12 Dec 2026 · Branch: `claude/project-thread-rtr81y` (docs only; no code changed).

## What was done

Discussed all open design choices with JP first, incorporated his decisions, researched D2 and external coaching/app sources, and wrote both plain numbered drafts (every item marked **(Y)** or **(P)**, every gap marked **unknown**):

1. **`docs/drafts/m2-planned-sessions.md` (`f0092e1`):**
   - Ported planned-session and workout-builder layout from v1 (`JRyds/cyclotron` `origin/main` `1237691`: `calendar.html`, `_cal_pop.html`, `calendar_note.html`, `workouts.html`, `workout.html`, `workout_edit.html`, `builder.js`, `calendar.js`, `plan.py`, `workouts.py`, migrations `0021` and `0022`), building on Milestone 1 (`docs/drafts/m1-diary-screens.md`).
   - Recorded JP's 12 Dec decisions: cycling-only library-backed workouts; v2 intent + 6 tests (`cyclotron/activities/_input.py`) instead of v1's 9 tags so matching copies straight into `activities_input.label` (annex C.5.10, easy to expand later); Calendar Notes + Dated Goals read from Coach Profile `goals`; `Workouts` button in Calendar top bar keeping the 5-item menu (mirroring the `calendar` vertical slice); clean Calendar grid without YTD/consistency/records clutter.
   - Caught and addressed a v1 UI gap for Milestone 2: v1's manual match picker only appeared after a session became `Missed` (the next day), whereas Milestone 2 has no Edge push yet (Milestone 4), so manual matching must also be offered on **today** alongside exact-name auto-matching (annex E.25).
   - Carried all annex C.17.1–2 and E.24 workout/target rules (% of FTP 30–300%, % of max HR 50–100%, half-up conversion, non-ERG ≥ 3 min rule, versioned edits).

2. **`docs/drafts/m3-coach-month.md` (`3a257aa`):**
   - Defined 4-week Monday–Sunday planning triggered by a **Plan month** button on Calendar (0–3 short planning questions first; zero tokens spent automatically per D4), delivered as **one whole-month Accept/Decline card** with a week-by-week preview and plain list of changes (**Added**, **Moved or changed**, **Removed**).
   - Defined post-ride plan edits inside the existing **Get coaching** flow (`suggestions` level, zero extra API calls, scoped to the next 7–14 days), plus ad-hoc replanning in Coach chat, protecting past/matched sessions and respecting `athlete`-placed sessions.
   - Quoted every existing planning rule in D2 (`docs/d2/sports-science-reference.md` and `docs/d2/coaching-methods.md`) with exact sections (season phases, base-to-build < 5% decoupling, easier weeks, TRIMP vs TSS load progression, intensity mix bands, taper/breaks/busy spells, reactive test triggers, autonomy-supportive style).
   - Listed **7 D2 planning gaps as `unknown`** with verified coaching/app sources (checked 12 Dec 2026: Joe Friel / TrainingPeaks, Stephen Seiler 2010 & 2013, TrainerRoad, Garmin Cycling Coach, Xert, CTS) and recorded JP's 12 Dec preferences on three of them (Base ↔ Build ongoing cycling when no race date exists; reactive-only test cadence; never cram missed hard sessions + call out repeated weekly misses to redesign).

## Commits on `claude/project-thread-rtr81y` (docs only)

- `f0092e1` — Draft Milestone 2 planned sessions and workout builder (`docs/drafts/m2-planned-sessions.md`)
- `3a257aa` — Draft Milestone 3 coach month planning and D2 gap audit (`docs/drafts/m3-coach-month.md`)
- This report and `docs/HANDOFF.md` update (sections 5 and 7).

## Checks run and results

- **Docs only:** no Python, HTML, CSS, or migration files changed, so `ruff` / `lint-imports` / `pytest` were not triggered by code edits.
- **Code & spec verification:** checked directly against `docs/d2/sports-science-reference.md`, `docs/d2/coaching-methods.md`, `docs/d2/v1-rules-carried.md` (annex C.5.10, C.17.1–2, E.24, E.25), `docs/d3/technical-design.md`, `docs/d4/screens.md`, `.importlinter`, `cyclotron/activities/_input.py`, `cyclotron/activities/_store.py`, `cyclotron/trends/_days.py`, `cyclotron/coach/_schema.py`, `cyclotron/coach/_chat.py`, `cyclotron/coach/house.md`, `cyclotron/web/_rider.py`, `cyclotron/web/templates/home.html`, and v1 `JRyds/cyclotron` `origin/main` (`1237691`).
- **External sources verified (12 Dec 2026):** Joe Friel (*Cyclist's Training Bible* / TrainingPeaks recovery week & missed-workout guidance), Seiler (2010) session intensity distribution, Seiler et al. (2013) 4×8 vs 4×4/4×16 interval study, TrainerRoad Plan Builder / Garmin Cycling Coach / Xert ongoing-fitness structures, Intervals.icu Morton 3-parameter eFTP comparison.

## Open items & new proposals for Claude and JP (Tuesday 15 Dec)

1. **D2 planning gaps (`m3-coach-month.md` §4):** 7 items marked **unknown** for Claude to formalize in D2 §11 and `coaching-methods.md` (recovery-week reduction %, hard sessions/week & spacing, ongoing Base ↔ Build loop, reactive-only testing, TRIMP progression stance, missed-session / chronic non-adherence rules, interval progression stance).
2. **M2/M3 technical unknowns (`m2-planned-sessions.md` §7, `m3-coach-month.md` §5):** unmatch-by-hand flow, `.fit` download timing (M2 vs M4), `plan` action card JSON schema and step validation in `coach/_checks.py`, `'plan'` thread kind & effort level, library workout reuse, and whether `calendar_goals` is needed alongside Coach Profile `goals`.
3. **New product proposal from JP — dedicated `Progress` page (D4 addition):**
   - JP wants factual, non-gamified motivation for beginner/recreational cyclists (including Sofia) without cluttering Calendar or turning Home *For you* into a noisy inbox.
   - Moving the existing read-only rider profile out of Settings (`Settings → What your rides show`, `cyclotron/web/_rider.py`) into a calm top-level **Progress** page gives one home for: (a) active goals (tapping opens existing Figure history with a dotted target line), (b) neutral 4-week plan consistency (excluding break/illness weeks) and year-to-date distance/time/climbing, (c) a quiet chronological "Recent wins" list (new power records, aerobic decoupling/HR wins, longest ride / biggest climb — tapping directly to the ride, no dismiss buttons), and (d) the 21-duration power records and aerobic trends currently buried in Settings.
   - Kept out of M2/M3 so Claude and JP can place and design it cleanly in D4 on Tuesday.
4. **New product proposal from JP — reviving a one-stop full Activity page (D4 revision):**
   - JP wants to return to his original goal of using CycloTron as a one-stop app for day-to-day ride review (accepting that Garmin Connect remains required for device/zone settings and Garmin-only features).
   - D4 (`docs/d4/screens.md`) already noted *"JP: needs more thought"* on the activity page. Verified that `activities_streams` (all 1-second numeric FIT columns including GPS), `activities_parts` (laps, workout steps, ClimbPro, strength sets), and `analysis_bundles` already store the data needed; porting v1's approved `activity_page.html` (map, charts, Stats/Zones/Curve/Efforts/Laps/Intervals/Sets — minus Garmin estimates and unused C.18 fields) is a clean `web`-only milestone requiring zero backend/DB changes.
5. **Note on `Estimated FTP from rides` (`cyclotron/trends/_days.py:40-45`):**
   - Discussed its limitation (drops during normal training blocks without a 20-min all-out; blind to < 20 min efforts unlike `CP from rides`). JP confirmed he wants to keep it as the quiet footer line on the Home FTP card (`home.html:48`) as a subtle motivator after strong unstructured rides, while relying on the 3 FTP retest signs (M5) + `CP from rides` for retest decisions.
