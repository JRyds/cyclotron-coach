# Review: Progress page draft (Claude, Opus, 16 Dec 2026)

Read-only. Nothing changed, nothing pushed. Draft: `docs/drafts/progress-page.md` on `claude/project-thread-rtr81y`
(347416e). The draft has not changed since Gemini wrote it on 12 Dec (only commit `5a72214`), so none of the four
fixes from the 15 Dec review are in it yet.

## Verdict
Not sound to build as written. The idea and the data sources are right, and most of it needs no new tables. It needs
7 fixes in the draft and 6 decisions from JP first. Build after those, as its own small release.

## What I read
- cyclotron-coach (rtr81y, 347416e): docs/HANDOFF.md, docs/TRACKER.md, docs/gemini/rules.md, docs/drafts/progress-page.md,
  docs/reports/drafts-review-15-dec.md, docs/reports/progress-and-activity-mockups.md, docs/reports/m2-m3-drafts.md (§3),
  docs/drafts/m3-coach-month.md, docs/d4/screens.md, docs/d2/sports-science-reference.md (§6, §8, §11, §13, §16),
  docs/d3/technical-design.md (lines 51, 407, 496-498), .importlinter.
- Live code: web/_rider.py, web/templates/settings/rider.html, web/_history.py, web/_sections.py, web/templates/base.html,
  web/templates/settings/profile.html, web/_profile.py, web/_home.py, web/_calendar.py, web/static/style.css (gcard, focus-cols, ln-goal),
  athletes/_profile_clean.py, dataprofile/api.py, _parts.py, _rides.py, trends/api.py, _progress.py, _days.py, _breaks.py,
  calendar/api.py, _view.py, activities/_store.py (list_items, columns), coach/_parts.py, sync/_work.py.
- v1 (JRyds/cyclotron origin/main 1237691): app/templates/base.html (menu), _card_coach_data.html, card.html, home.html,
  profile/goals.html, app/card_pages.py, app/card_health.py (ln-goal), app/progress.py.

## v1 side by side
- v1 has no Progress page. Its nearest page is "What the coach reads" (`/cards/coach-data`): its own page in v1's card
  page layout (card.html, back link to Home, title with icon), reached from a link at the foot of Home
  (home.html:149), with the tables in `_card_coach_data.html`. v2 moved it into Settings (D4 screens.md:68).
  So taking it out of Settings onto its own page is closer to v1, not further.
- v1 goals: free-text target, type, measure, by-date, own words (profile/goals.html); shown on the Calendar as goal items.
  No goal cards, no target line on a goal chart. v1's dotted `.ln-goal` line was only the step goal on the Steps page
  (card_health.py:323).
- v1 had no year-to-date totals, no consistency figure and no "recent wins" list. These three sections are new layout.
  The draft builds them from v2's Home cards (`.gcard`, `.focus-cols`), which came from v1's Home. Acceptable, but they
  are new screens for JP to see before building (rule 7).
- v1's records table had the date as plain text, no link and no curve. Clickable dates and a Table/Curve switch are
  additions.

## Findings (severity, source)
1. **High. Goal history keys are still wrong.** Draft §4.1 names `/history/watts_at_set_hr`. The goal measures are
   `watts_at_z2`, `ftp`, `best_5min`, `best_20min`, `weight`, `other` (athletes/_profile_clean.py:18-25). Histories exist
   today only for `ftp` and `weight` (web/_history.py FIGURES). Data for the missing three exists: `watts_at_set_hr` is
   stored every day (trends/_days.py:80), per-ride best 5 and 20 min via `analysis.best_efforts` (trends/_progress.py:35).
   Also: "Watts at the middle of Z2" equals watts at set HR only while the athlete has not overridden set HR (D2 §16).
   Same as 15 Dec fix 1; not applied.
2. **High. Recent wins would go to the coach on every call.** The draft stores wins inside the data profile
   (`dataprofile_days.profile_json`). The coach gets the whole profile with every call (coach/_parts.py:40-48, D2 §13,
   D3 line 407). That changes what the coach is sent, adds tokens, and changes D2 §13's "nine parts". D3 line 498
   already plans to extend dataprofile with EF and durability records, so the place is right, but the coach package
   must leave wins out unless JP decides otherwise. Not in the draft.
3. **High. Consistency rule claims a source it doesn't have.** "Weeks overlapping a logged break or illness are
   excluded ... matching D2 §11". D2 §11 says nothing about consistency or excluding weeks. Unknown. Also: break kinds
   include `easy_week` (trends/_breaks.py:13), and breaks are only found once they have ended (D4 screens.md:27),
   so a current break would count as missed sessions. "Done" must mean a session matched to a ride
   (calendar `Session.activity_id`); a ride on another day that wasn't matched counts as missed.
4. **Medium. History starts 90 days before sign-up** (sync/_work.py:16). For a new athlete "Year to date" and
   "All time" records cover only that. YTD needs "since <first stored day>" when history starts after 1 January.
   Sofia's first months will show a short YTD. Not in the draft.
5. **Medium. Numbers in Recent wins are Gemini's, not sourced:** 90 days, 8 rows, "after at least 2 rides", ride
   ≥ 60 min for a decoupling win. D2 uses 20 minutes for decoupling (§6, TrainingPeaks) and < 5% (TrainingPeaks), 10 kJ/kg
   for durability (§8, v1's choice). Sourced: < 5%, 10 kJ/kg, 21 durations. Unknown: the rest. Same as 15 Dec fix 3.
6. **Medium. A single "best EF" ride is mostly noise.** D2 §6: HR at a set power varies about 3% ride to ride
   (Buchheit 2014); a change is real only when it persists over several rides. A "best block EF" win will fire on
   cool days. JP asked for it (D4 screens.md:29), so keep it, but word it as "best of this ride", not as a fitness gain,
   and include temperature (stored on the block).
7. **Medium. `target_value` changes the stored goal and three screens.** Today `target` is free text, 120 characters
   (_profile_clean.py:121). A number box changes the profile form, setup form and what the coach reads. No new table.
   JP said yes on 12 Dec to Gemini (draft §4.1); I can't see that conversation, so it's listed for confirmation.
8. **Medium. Overlap with Home "For you".** D4 (screens.md:29) and D3 (line 498) put new records on Home. They are not
   built yet (web/_home.py has none). Moving them to Progress changes an agreed screen: JP's call.
9. **Low. "Tapping any metric opens its Figure history"** (draft §13) is not true: histories exist for FTP, CP, VO2 max,
   EF, fitness line, durability; not for steady rides in 6 weeks, drift, block EF, watts at set HR in W.
10. **Low. FTP goal barely moves.** FTP changes only by test or by hand (D2 §10, "Garmin's estimate never used"). A card
   "12 W to go" will sit still for months. Show estimated FTP from rides beside it, as Home does (D4 screens.md:33).
11. **Low. Small gaps:** `/settings/profile#goals` has no `id="goals"` (settings/profile.html:49); goal count is
   unlimited (web/_profile.py:15), so the grid must cope with many; "weight" goal needs "kg to go" in the right direction.
12. **Low. Two drafts, two consistency figures.** M3 (m3-coach-month.md:18, 50-53, 114) reads "planned vs done" and
   quotes CTS 90% / 70% (unchecked). Progress and the coach must use one function so the numbers agree.

## Layering check (D3, .importlinter)
- Fits. `web` may call `athletes`, `activities`, `trends`, `dataprofile`, `calendar`. `dataprofile` sits below `calendar`,
  so dataprofile must not read planned sessions: consistency is worked out in `calendar` (new `calendar.consistency()`
  in api.py), wins in `dataprofile` (new private file, e.g. `_wins.py`). No new tables.
- New files: web/_progress.py, templates/progress.html (split if near 300 lines). web/_history.py is 173 lines;
  three more figures plus a target line fit under 300.

## What it needs from, or gives to, Milestone 3
1. Goals live only in the coach profile. D3 still lists a `calendar_goals` table (m3 draft open item 4). Decide now,
   or Progress and M3 read goals from two places.
2. Add `target_value` before M3, so M3's "coach profile update" card includes it and the goal shape changes once.
3. One `calendar.consistency()` used by Progress and the M3 coach package.
4. Wins kept out of the coach package now; M3 may later choose to send them (encouragement setting).

## Risks and missing tests
- Tests needed: wins from stored rides, with first-import noise; hidden rides excluded (activities list excludes by
  default); one ride with many records shows as one row; YTD per sport and the "since" date; consistency with matched,
  missed, moved and deleted sessions and with breaks; coach package unchanged by wins; `/settings/rider` redirect;
  target line on each goal history; goal with no number.
- Page load: if no sync ran today the page builds the whole profile from every ride (web/_rider.py, same as today).
  Fine for two people.

## Build order (when JP says yes)
1. Fix the draft (findings 1, 3-7, 9-12) and get JP's six decisions.
2. Goal histories for watts at Z2, best 5 min, best 20 min, with target line; `target_value` on goals.
3. `calendar.consistency()` with tests.
4. Wins in dataprofile, kept out of the coach package, with tests.
5. `/progress` page (goals, consistency and YTD, wins, records, the moved tables), menu, Settings redirect.
6. Phone and laptop click-through, side by side with v1 card page.

## Could not check
- Gemini's clickable mockup JP saw on 12 Dec: kept out of git, served from Gemini's scratch folder.
- JP's 12 Dec yeses recorded in the draft: only Gemini's account of them.
- Real rides: no data in this container, so no wins list tried on real history.
- CTS 90% / 70% consistency figures quoted in the M3 draft.

---
## Second pass, 16 Dec 15:20 Berlin: Gemini's clickable mockup and JP's answers

### Where I looked for the build and the mockup
- GitHub, JRyds/cyclotron-coach: every branch (no `/progress` route or progress file on any of them), all 16 PRs (none for Progress).
- JP's laptop, CycloTron-Work\cyclotron-coach (checked out on gemini/m2-fixes; local branches listed): no Progress code.
- Found the mockup: `C:\Users\jpryd\.gemini\antigravity\brain\10463dd3-df1b-43ae-aa18-c62965263ccb\scratch\mockups\`
  (progress.html 12 Dec, index.html, mockups.css, server.py on port 8752, using v2's real style.css). This is what Gemini
  "built": a static page with sample data. No app code for Progress exists anywhere I can reach.

### Mockup checked line by line
1. Power records table is not v2's list. The mockup says "exact v2 list" but shows 15 min, 45 min, 1 h 30 and 3 h, which
   v2 doesn't record, and leaves out 1 s, 2 s, 20 s and 5 h. v2's list: science/_metrics.py:28. The real page will use
   the real list (dataprofile already does), but the table JP approved was wrong.
2. "Durability after 15 kJ/kg" (a win and the Aerobic table). v2 steps are 10, 20, 30, 40 kJ/kg (science/_metrics.py:30,
   D2 §8). 15 kJ/kg was a Gemini idea in real-ride-check.md, never agreed.
3. "+4.5% since baseline" beside watts at Z2 is the fitness line, which averages EF and watts (D2 §16), not the change in watts.
4. Watts at Z2 pop-up says "Fitted across steady endurance rides". v2: median power of minutes within 4 bpm of set HR over
   4 weeks; a fit only when there are too few minutes (D2 §16).
5. FTP pop-up "steady upward steps every 2-3 months": no source.
6. Real effort column drops v2's "(best real watts)" note that today's page shows (settings/rider.html).
7. Six new styles that neither v1 nor v2 has: goal-grid, win-row, profile-cols, rec-link, disclosure-panel, goal-target.
   The draft says "no new visual language". Each needs an existing v1/v2 pattern instead (gcard grid, activity-row, kv tables).
8. "Edit goals" goes to the Settings form. Goals are set with the coach (onboarding chat, coach profile proposals,
   coach/methods.md:68-71), so the link should open Coach chat.
Matches v2: goal cards, consistency, YTD cards (layout), table columns, typical rides, load by week, recovery, technique,
capacity wording, VO2 max window, event countdown arithmetic.

### JP's answers (16 Dec)
- Menu item, records on Progress only, wins kept out of the coach package, goals only in the coach profile: yes.
- Breaks: dropped from this review.
- 90 days of history: expected and agreed. Hand-entered older bests: see recommendation in the thread.
- Goals: set in conversation with the coach; all current goals and data are test data.
