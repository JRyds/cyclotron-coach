# Proposal: Progress page (D4 addition)

Draft by Gemini, 12 Dec 2026. Rewritten by Claude on 16 Dec 2026 with the fixes from `docs/reviews/progress-page-review-16-dec.md` and JP's answers. Docs only: nothing is built in app code. **This file is what Gemini builds from.** There is no Progress code anywhere; the only thing Gemini made is a static mockup with sample data, now in the repo at `docs/drafts/mockups/progress.html` and `mockups.css` on branch `gemini/progress-mockup` (5711341). It was checked line by line on 16 Dec (`reviews/progress-mockup-check-16-dec.md`, project files). This draft overrides it wherever they differ, except for styles (section 2) and the items in section 4 row 8.
Markers: **(Y)** JP asked for it or said yes; **(P)** proposal; **unknown** = no source found, stated once.
Checked against: `docs/reports/m2-m3-drafts.md` §3, `docs/d4/screens.md`, `docs/d2/sports-science-reference.md` (§6, §8, §11, §13, §16), `cyclotron/web/_rider.py`, `_history.py`, `_sections.py`, `_profile.py`, `cyclotron/athletes/_profile_clean.py`, `cyclotron/dataprofile/`, `cyclotron/science/_metrics.py`, `cyclotron/trends/`, `cyclotron/web/static/style.css`, v1 `JRyds/cyclotron` (`_card_coach_data.html`, `card.html`).

---

## 1. Purpose and navigation

1. **(Y)** One calm, factual page for goals, steady training rhythm, recent improvements and the records. No gamification: no streaks, badges, points, confetti, leaderboards or red "missed" marks. Every number comes from stored rides, weigh-ins and planned sessions.
2. **(Y)** The read-only rider profile ("What your rides show", `web/_rider.py`, `templates/settings/rider.html`) moves out of Settings onto Progress at `/progress`. v1 had the same content as its own card page (`/cards/coach-data`, linked from Home), so this is closer to v1, not further.
3. **(Y, JP 16 Dec)** Progress is menu item 6: `Home, Activities, Calendar, Progress, Coach, Settings`. The old link `/settings/rider` keeps working and redirects to `/progress#rider-data`. Settings loses the "What your rides show" row.
4. **(Y, JP 16 Dec)** New power records, best block EF and best durability are shown on Progress only, not on Home "For you". Edit `docs/d4/screens.md` line 29 and D3 `technical-design.md` line 498 to say so. Home may later carry one plain link ("2 new records → Progress"); that is not part of this build.

## 2. Page layout

Page frame as v1's card page (`card.html`: back link to Home, title with icon) in v2's wide shell. **Styles: use the mockup's (JP 16 Dec: "keep the styles").** Copy the mockup's classes from `docs/drafts/mockups/mockups.css` into `web/static/style.css`: `goal-grid`, `goal-target`, `win-row` (with `win-body`, `win-meta`, `win-ride`, `win-detail`), `profile-cols`, `rec-link`, `disclosure-panel`. None of them exist in v1 or v2 today, so this knowingly departs from the v1-layout rule (rules.md 11) for this page; it is JP's decision and is not to be re-opened. Everything else (`.gcard`, `.focus-cols`, `.panel`, `table.kv`, `.table-scroll.wide`, the `data-pop` pop-out) is the existing style. **Order (JP 16 Dec):** build the page with the mockup's styles, JP looks at it running, and only if he wants the app's regular styles they are switched afterwards as a separate small change. So put the copied classes in their own block in `style.css`, headed `/* Progress page styles (from the mockup) */`, with nothing else mixed in, so a later switch to `.gcard`, `.activity-row` and `table.kv` touches that block and the templates only. Mockup-only styles for the Activity page (coach-summary, map, curve, sort buttons) are not part of this build.

### Section A: Goals
5. **(Y)** Read from `athletes.coach_profile()` (goals section, `athletes/_profile_clean.py`). Goals live only in the coach profile; there is no goals table (JP 16 Dec).
6. **(Y, JP 16 Dec)** A quiet **Edit goals** link in the section head opens **Coach chat**, because goals are set in conversation with the coach (onboarding chat, coach profile proposals, `coach/methods.md`). It does not link to the Settings form. Empty state: "No goals set yet. Tell the coach what you are aiming for." with the same Coach link.
7. **(Y)** One `.gcard` per goal. The number of goals is not limited (`web/_profile.py`), so the grid wraps.
   - **Figure goals.** The measures that exist are `watts_at_z2`, `ftp`, `best_5min`, `best_20min`, `weight`, `other` (`athletes/_profile_clean.py:18-25`). Card: label, target, current stored value with unit, optional `by` date, one neutral line (`12 W to go`, `Reached`; for `weight` the direction follows whether the target is lower or higher than now). Tapping opens the existing Figure history pop-out with a dotted target line (`.ln-goal`, `style.css`).
   - **FTP goal.** FTP changes only by a test or by hand (D2 §10; Garmin's estimate is never used), so the card also shows the estimated FTP from rides, labelled as such, as Home does (`docs/d4/screens.md` line 33). Otherwise "12 W to go" would sit still for months.
   - **Event goals:** name, date, neutral countdown (`18 weeks away`); tapping opens that month on the Calendar.
   - **General goals:** the athlete's own words and optional date; not clickable.
   - **Other (`other` measure):** no number, no chart; shown as a general goal.
8. **(Y, JP 16 Dec)** **Target number.** The coach stores a figure goal's target as a number (`target_value`, plus the unit from the measure) next to the free text. Changes: the goal shape in `athletes/_profile_clean.py` (today `target` is free text, 120 characters), the coach profile proposal (so the coach writes the number), and what the coach reads. No new table. A goal with no number still shows its text and has no target line. The setup and Settings forms show the number but are not the way goals are set.
9. **Goal figure histories.** Histories exist today only for `ftp` and `weight` (`web/_history.py` FIGURES). Add three, with no new tables:
   - `watts_at_z2`: **watts at the middle of Z2.** It equals `watts_at_set_hr`, stored every day (`trends/_days.py:80`), while the athlete has not overridden set heart rate (D2 §16); if overridden, the card says which heart rate it uses. Key: `/history/watts_at_z2`.
   - `best_5min` and `best_20min`: per-ride bests from `analysis.best_efforts` (`trends/_progress.py:35`). Keys: `/history/best_5min`, `/history/best_20min`.
   - Each history draws the goal's target line.
   - **Watts at Z2 shows the watts change only** (JP 16 Dec), against its own baseline (`whr / baseline whr - 1`, `trends/_aerobic.py:106-107`), labelled as a change in watts. It is not the fitness line, which averages EF and watts (D2 §16, line 318). The baseline counts only after 6 complete weeks and 5 rides, so before that the card shows no percentage. The mockup's "+4.5% since baseline" is sample data and its label did not say which of the two it was.

### Section B: Consistency and Year to date
10. **(Y)** Three cards (`.focus-cols`).
    - **4-week consistency.** Counts the last 4 full Monday to Sunday weeks. A session is **done** only when it is matched to a ride (`calendar` `Session.activity_id`); a ride on another day that was not matched counts as missed. Shows `11 / 12 sessions` and `92% of planned`. One function, `calendar.consistency()` in `calendar/api.py`, used by Progress and by the coach package in Milestone 3, so both show the same number. `dataprofile` sits below `calendar` in `.importlinter`, so `calendar` works it out, not `dataprofile`.
    - **Fallback.** With no planned sessions in the last 4 weeks, show `4-week riding` (rides, hours, active weeks) instead of `0 / 0` (JP, 12 Dec).
    - **Year to date, cycling:** distance headline, with time, climbing and rides underneath, from `activities.list(athlete_id, start="<year>-01-01")`. **All sports:** total time with a per-sport line, or a `Cycling | All sports` switch.
11. **History starts 90 days before sign-up** (`sync/_work.py:16`; JP 16 Dec: expected). For an athlete whose first stored day is after 1 January, "Year to date" and "All time" say `since <first stored day>`.

### Section C: Recent wins
12. **(Y)** One panel of `.activity-row` rows, newest first, each opening `/activities/<id>`. No dismiss buttons, no badges.
13. **(Y, JP 16 Dec)** Wins are worked out inside `dataprofile` (new private file, e.g. `_wins.py`; stored in the existing `dataprofile_days.profile_json`) but are **left out of what the coach is sent**: `coach/_parts.py` and D2 §13's nine parts do not change, and a test checks the coach package is identical with and without wins. Milestone 3 may choose to send them later.
14. Eligible wins:
    - New power records across the 21 durations the app already stores (`science.BEST_EFFORT_SECONDS`: 1, 2, 5, 10, 15, 20, 30 s, 1, 2, 3, 5, 7, 10, 12, 20, 30 min, 1, 2, 4, 5, 6 h), all-time or 90-day.
    - Best steady Z2 block EF, or decoupling under 5% (TrainingPeaks, D2 §6) on a steady ride of at least 20 minutes (D2 §6). Word EF as "best of this ride" and show the temperature stored on the block. Heart rate at a set power varies about 3% from ride to ride (Buchheit 2014, D2 §6), so one block is not shown as a fitness gain.
    - Durability: new best 5 or 20 minute power after 10, 20, 30 or 40 kJ/kg (`science.DURABILITY_KJ_PER_KG`, `science/_metrics.py:30`, D2 §8 line 173, v1 constant 30). The mockup's 15 kJ/kg comes from Gemini's `docs/reports/real-ride-check.md` (lines 12, 76-88, 102, 173): on 20 real rides, 10 kJ/kg fires on 9, 20 on 1, 30 and 40 on none, and 15 would fire on 4. **JP said yes on 16 Dec**: the list becomes 10, 15, 20, 30, 40 (section 5b). That is a change to the science list, so it is its own small change made before this build; Progress then uses the list as it stands.
    - Longest ride (time, distance) and most climbing in a ride.
15. **Noise control (P).** Group all wins from one ride on one row. Show a win only when it beats an earlier stored ride, so the first import does not create a wall of "records". Hidden rides are excluded. Window and cap (last 90 days, 8 rows, `<details>` for older) are layout choices with **no source**; Claude may change them after seeing real data.

### Section D: Power records
16. **(Y)** The table from `dataprofile` (`rider.html`): Duration, All time, 90 days, 6 weeks, Real effort, with the **real 21 durations** listed in 14 (D2 §5 line 97, `science/_metrics.py:28`). I found no source for the mockup's 15 min, 45 min, 1 h 30 and 3 h (not in v1's `POWER_RECORDS`, D2 or the code), and it left out 1 s, 2 s, 20 s and 5 h. The mockup was read in full on 16 Dec and this list is confirmed against it. Keep today's "(best real watts)" note on the Real effort column.
17. **(P)** Record dates link to `/activities/<activity_id>` (the id is already stored, `dataprofile/_parts.py:32`). Optional `Table | Curve` switch using the Activity page's curve pattern.
18. **Older personal bests:** see section 5. Not built.

### Section E: What your rides show (moved from Settings)
19. Aerobic and Capacity panels, Typical rides (6 weeks), Load by week, Usual recovery range, Pedalling technique (Rally rides only), as `rider.html` shows them today, with two additions (**JP yes, 16 Dec**): the Aerobic panel also shows **Z2 block EF (6 weeks)** with its block count and **Latest durability** (watts, duration, kJ/kg step and date). The data already exists (`dataprofile/_parts.py` `z2_block_ef_6w`, `z2_blocks_6w_n`, `durability_latest`), so the change is in `rider.html` only. The mockup's other wording (`(easier week)` note, `(20-min test)` after FTP) has no source and is not carried over.
20. **Pop-ups:** each figure uses the app's existing guide text (the plain-English 3-part guides from 2.0.5, `docs/reports/figure-guides-check.md`). Do not write new wording. The mockup's "Fitted across steady endurance rides" is wrong: watts at set HR is the median power of minutes within 4 bpm of set HR over 4 weeks, fitted only when there are too few minutes (D2 §16). "Steady upward steps every 2-3 months" for FTP has no source and is not used.
21. Tapping a figure opens a Figure history **only where one exists**: FTP, CP, VO2 max, EF, fitness line, durability, and the three new goal histories. Steady rides in 6 weeks, drift, block EF and watts at set HR in W have none; they are not clickable.
22. **(P)** Deeper tables (Typical rides, Load, Recovery, Technique) sit in a `<details>` ("More from what the coach reads"), open on laptop, closed on phone.

## 3. Data and architecture (no new tables)

- `web` may call `athletes`, `activities`, `trends`, `dataprofile`, `calendar` through their `api.py` (`.importlinter`).
- New: `web/_progress.py`, `templates/progress.html` (split if near 300 lines); `calendar.consistency()`; `dataprofile/_wins.py`; three histories in `web/_history.py` (173 lines today; stays under 300).
- Page load: if no sync ran today the profile is built from every ride, as `web/_rider.py` does now. Fine for two people.

## 4. Decided

| # | Decision | Who, when |
|---|---|---|
| 1 | Progress is menu item 6; `/settings/rider` redirects | JP 16 Dec |
| 2 | Records on Progress only | JP 16 Dec |
| 3 | Recent wins are not sent to the coach | JP 16 Dec |
| 4 | Goals only in the coach profile (no `calendar_goals`) | JP 16 Dec |
| 5 | Real 21 durations; durability steps 10/15/20/30/40 kJ/kg (JP 16 Dec); watts at Z2 shows watts only; existing guide text; mockup styles kept (JP 16 Dec); Edit goals opens Coach chat; target stored as a number | JP "just do whatever" 16 Dec, Claude's recommended answers applied |
| 6 | 4-week riding fallback before planned sessions exist | JP 12 Dec |
| 7 | 90 days of history is expected | JP 16 Dec |
| 8 | Build with the mockup's styles (six new classes, in their own named block in `style.css`); JP reviews it running; switching to the app's regular styles is an optional separate small change afterwards. Departs from the v1-layout rule on purpose; not to be re-opened | JP 16 Dec |
| 9 | Aerobic panel adds Z2 block EF and Latest durability | JP 16 Dec |
| 10 | Durability steps become 10, 15, 20, 30, 40 kJ/kg (own small change first) | JP 16 Dec |

## 5. Open decision: older personal bests (JP asked 16 Dec)

**Question.** The app's history starts 90 days back, so "All time" is really "since 90 days before sign-up". JP's real bests may be older. Can they come from Garmin's personal-records page (`https://connect.garmin.com/app/personal-records`) automatically instead of being typed in?

**What was checked (16 Dec 2026).**
1. **Garmin's Personal API library the app uses** (`garmin-connect-personal-api-python` 1.1.0, D3 §3): its client lists 25 methods (stress, steps, sleep, HRV, weight, summaries, activities, download and so on). No method or text for personal records appears in `client.py` or the package. So the app's current Garmin link **cannot** read personal records. Source: wheel downloaded and searched, 16 Dec.
2. **python-garminconnect 0.3.22** (unofficial, the library D3 plans for 2.3 workout push) has `get_personal_record()` (`GET /personalrecord-service/personalrecord/prs/<name>`, optional `includeHistory`, `months`), `get_personal_record_types()`, `get_personal_record_candidates()` and `get_personal_records_for_activity(id)` (`garminconnect/api/achievements.py`). So the data **can** be fetched by that library. Caveats: it signs in with Garmin email, password and MFA, not the Personal API key; it is unofficial and had 7 to 8 sign-in or rate-limit fixes between March and November 2026 (`docs/reviews/workout-push-research.md`); and D3 and JP's 16 Dec Intervals.icu route may mean it is never installed.
3. **What it returns for cycling: unknown.** The library's own docstring maps record type ids only for running (1 km to marathon). Whether Garmin's page holds cycling power-duration records, or only things like longest ride and biggest climb, is not documented in the library, and I could not sign in to JP's Garmin account to look. Also unknown: whether the records are stored as watts for the same durations the app uses (1 s to 6 h).
4. **Official Garmin developer APIs** (Activity, Health, Training): the research file lists no personal-records API. Unknown beyond that.

**Recommendation.** Do not add a table or a manual entry form now. Instead: (a) Progress ships with "All time" labelled `since <first stored day>`, which is honest and needs nothing; (b) when `python-garminconnect` is installed for the workout push (2.3), add one test call to JP's real account to see what cycling records Garmin returns; (c) if it returns power records, show them in a separate small "Garmin personal records" list beside the app's own table (never merged into it, since Garmin's figures could differ), with the table decided then. If JP wants older bests before that, the cheaper route is a longer first import from his Garmin history, which is a change to the 90-day choice and JP's call.

**Not decided.** Waiting for JP's yes or no on the recommendation.

## 5b. Open for JP: mockup values with a possible basis
- **15 kJ/kg durability step. DECIDED yes (JP 16 Dec).** Add 15 to `DURABILITY_KJ_PER_KG` (10, 15, 20, 30, 40), D2 §8 line 173 and its tests, as its own small change before the Progress build. 5 kJ/kg (Gemini's optional extra) is not added.
- **FTP pop-up "steady upward steps every 2-3 months".** No source found anywhere; the app's existing FTP guide says only that it moves when you update FTP (`web/_history_guides.py`). Use the existing guide unless JP knows a source.

## 6. Tests the build needs
Wins from stored rides including first-import noise; hidden rides excluded; one ride with many records is one row; coach package unchanged by wins; YTD per sport and the "since" date; consistency with matched, unmatched, moved and deleted sessions; `/settings/rider` redirect; target line on each goal history; goal with no number; goal with many cards; `weight` goal direction; `other` goal.

## 7. Build order (starts only on JP's yes)
1. Goal histories (watts at Z2, best 5, best 20) and `target_value`, with tests.
2. `calendar.consistency()`, with tests.
3. Wins in `dataprofile`, kept out of the coach package, with tests.
4. `/progress` page, menu item, Settings redirect.
5. Laptop and phone click-through beside v1's card page.
