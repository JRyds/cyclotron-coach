# Task: Build the Progress page

Name for this task: **progress-page**. Written by Claude on 16 Dec 2026 from the merged draft
`docs/drafts/progress-page.md` (PR #17, `e6b260b`) and JP's decisions of 16 Dec (listed in the draft, section 4).
**You build, Claude reviews.** Nothing here goes live until Claude has reviewed it, CI and the PR checklist are green,
and JP has said merge. JP's yes to build this was given on 16 Dec 2026.

**The draft is the spec. This file only says how to build it and what to check.** Build exactly what the draft says.
Do not add, narrow or drop anything. Anything else you think is missing, or any wording you think is wrong: list it for
JP with a recommendation, do not build it (rules.md items 8 and 10). Where the mockup and the draft disagree, the
draft wins, except for the styles (draft section 2). Unknown stays marked **unknown**; invent no number, label, name
or threshold (rules.md items 5 and 6). Never mention break weeks anywhere (the mockup has "break weeks excluded";
do not copy it).

## Step 0: handover first
Before any building, open your first message with the list of files you read, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 6 points here) and `docs/TRACKER.md`.
3. `docs/drafts/progress-page.md`, all of it.
4. `docs/reports/progress-and-activity-mockups.md` (how the mockup came about).
5. The mockup: `docs/drafts/mockups/progress.html` and `mockups.css` on branch `gemini/progress-mockup` (`5711341`).
   It has sample data only. Read it for markup and styles; take no number or wording from it that the draft does not
   confirm.
6. `docs/reports/real-ride-check.md` lines 12, 76-88, 102, 173 (the 15 kJ/kg evidence).
7. The code named under each item below. Read it before you change it.
8. `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
If anything here conflicts with the code, **stop and report it to JP**; do not work around it.

## Branch
Create **`gemini/progress-page` from `origin/claude/project-thread-rtr81y`** (latest; version 2.1.1 at the time of
writing). Never push code to a `claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`.
Do not merge. One change per commit, at least one commit per item (HANDOFF section 3).
First commit (docs only): copy the mockup into the build branch with
`git checkout origin/gemini/progress-mockup -- docs/drafts/mockups/` so reviewers can see it beside the code.
The mockup files are not served by the app and are never imported.

## Item 0: durability step 15 kJ/kg (its own small commit, first)
JP said yes on 16 Dec (draft sections 2 item 14 and 5b). Real-ride evidence: on 20 real rides 10 kJ/kg fires on 9,
20 on 1, 30 and 40 on none, and 15 would fire on 4 (`docs/reports/real-ride-check.md`).
1. `cyclotron/science/_metrics.py:30`: `DURABILITY_KJ_PER_KG = [10, 15, 20, 30, 40]`. Do not add 5 kJ/kg.
2. `docs/d2/sports-science-reference.md` section 8, the line "Best 5 and 20-minute power after 10, 20, 30 and 40
   kJ/kg" (line ~173): add 15 and say it was added on 16 Dec 2026 on JP's yes, with the 4-of-20 evidence. Also
   `docs/d2/v1-rules-carried.md` line 742 and `docs/d3/traceability.md` line 434 if they list the values.
3. Tests: `cyclotron/science/tests/test_metrics.py` (and any test that lists the steps) expect the new list; add one
   test where a ride crosses 15 kJ/kg and the durability point for 15 appears. Find every other place that reads the
   list (`grep -rn "DURABILITY_KJ_PER_KG\|kj_per_kg\|kJ/kg" cyclotron`) and say in the report what you found, including
   whether stored `analysis_bundles` for old rides need re-processing (**unknown**: check `PROCESSING_VERSION` and
   how the app re-reads old bundles, and report; do not guess).
4. No page changes in this item.

## Item 1: goal figure histories and the target number
Draft sections 2 items 8 and 9. Code: `cyclotron/web/_history.py` (FIGURES, 173 lines), `_history_guides.py`,
`cyclotron/trends/_days.py:80`, `trends/_progress.py:35`, `trends/_aerobic.py:85-125`,
`cyclotron/athletes/_profile_clean.py:18-25` (goal measures), `cyclotron/coach/` (profile proposal and
`methods.md`), `cyclotron/web/_profile.py`.
1. **Three new histories**, no new tables: `/history/watts_at_z2`, `/history/best_5min`, `/history/best_20min`.
   - `watts_at_z2`: watts at the middle of Z2 = the stored `watts_at_set_hr` series while set heart rate is not
     overridden. If overridden, the pop-out says which heart rate it uses. Shows the **watts change only**, against its
     own baseline (`whr / baseline whr - 1`, `trends/_aerobic.py:106-107`), labelled as a change in watts. No
     percentage before the baseline exists (6 complete weeks and 5 rides: re-read `_aerobic.py` for the exact rule and
     quote it in the report). Never the fitness line.
   - `best_5min`, `best_20min`: per-ride bests from `analysis.best_efforts` (`trends/_progress.py:35`).
   - Use the existing guide texts from `_history_guides.py`; for the three new figures **write no new wording**: if
     there is no guide text for one of them, show the pop-out without a guide and list that as an open item for JP.
2. **Target line.** Each history draws the goal's target as the dotted `.ln-goal` line (exists in `style.css`).
   A goal with no number has no line.
3. **Target as a number.** A figure goal gets `target_value` (a number), kept next to the free-text `target`, in the
   coach profile goal shape (`athletes/_profile_clean.py`; unit comes from the measure). Update the coach profile
   proposal so the coach writes the number, and the coach instructions (`methods.md`) with one plain sentence saying
   so. Existing goals without a number keep working. No new table. The setup and Settings forms may show the number
   but are not the way goals are set (draft item 8). If cleaning `target_value` needs a range, it is **unknown**:
   accept any positive number and say so in the report.
4. Tests: each new history returns points and the target line; no line without a number; a goal with `target_value`
   survives clean/save/read; a profile proposal with a number round-trips; `watts_at_z2` shows no percentage before the
   baseline exists.

## Item 2: `calendar.consistency()`
Draft section 2 item 10. Code: `cyclotron/calendar/api.py` (150-line limit), `_view.py`, `_matching.py`,
`.importlinter`.
1. One function `calendar.consistency(athlete_id, today)` in `calendar/api.py` (put the work in a private file):
   the last 4 **full** Monday to Sunday weeks; a session is **done** only when matched to a ride
   (`Session.activity_id`); a ride on another day that was not matched counts as missed. Returns done, planned, and
   percent of planned. Nothing about break weeks.
2. `dataprofile` sits below `calendar` in `.importlinter`, so `calendar` works it out, not `dataprofile`. Check the
   contracts first; if the call cannot be made without relaxing one, stop and report to JP.
3. Fallback when there are no planned sessions in those 4 weeks: return a marker so Progress shows **4-week riding**
   (rides, hours, active weeks) from `activities.list`.
4. Tests: matched, unmatched, moved, deleted session; ride on another day unmatched counts as missed; no plan gives
   the fallback; the current partial week is not counted.

## Item 3: Recent wins in `dataprofile`, kept away from the coach
Draft section 2 items 12 to 15. Code: `cyclotron/dataprofile/` (`api.py`, `_parts.py:32` stores `activity_id`,
`_more.py`), `cyclotron/coach/_parts.py:40-48`, `science/_metrics.py:28-31`.
1. New private file `dataprofile/_wins.py`; wins stored in the existing `dataprofile_days.profile_json`. No new table.
2. Eligible wins, nothing else: new power records over the **real 21 durations** (`science.BEST_EFFORT_SECONDS`:
   1, 2, 5, 10, 15, 20, 30 s; 1, 2, 3, 5, 7, 10, 12, 20, 30 min; 1, 2, 4, 5, 6 h), all-time or 90-day; best steady Z2
   block EF, or decoupling under 5% on a steady ride of at least 20 minutes (D2 section 6); worded "best of this
   ride", with the temperature stored on the block; new best 5 or 20 minute power after a durability step
   (`DURABILITY_KJ_PER_KG`, now with 15); longest ride (time, distance); most climbing in a ride.
3. Noise control: group all wins of one ride on one row; a win counts only when it beats an earlier **stored** ride,
   so the first import does not make a wall of records; hidden rides excluded. The 90-day window and the cap of 8 rows
   (older ones in a `<details>`) are layout choices with **no source**; say so in the report.
4. **Wins are not sent to the coach.** `coach/_parts.py` and D2 section 13's nine parts do not change. Add a test that
   the coach package is identical with and without wins. If wins sit inside the profile the coach already receives,
   strip them where the package is built, inside `coach`, through `dataprofile`'s `api.py` only. Say in the report
   what you chose.
5. Tests: first-import noise (no records from the first ride seen), one ride with many records is one row, hidden
   rides excluded, each win kind fires on a crafted ride, the coach package unchanged.

## Item 4: the `/progress` page
Draft sections 1 to 3 and 2 sections A to E. Code: `web/_rider.py` (30 lines), `templates/settings/rider.html`
(70 lines), `web/_history.py`, `web/_profile.py`, `templates/base.html` (menu, line ~30), `web/api.py`, v1
`JRyds/cyclotron` `app/templates/card.html` and `_card_coach_data.html` for the page frame.
1. **Route and menu.** `/progress`; menu item 6 in `base.html`: `Home, Activities, Calendar, Progress, Coach,
   Settings`. `/settings/rider` redirects to `/progress#rider-data`; Settings loses the "What your rides show" row.
   Edit `docs/d4/screens.md` line 29 and D3 `technical-design.md` line 498 only if they do not already say records are
   on Progress only (they were updated in PR #17; check, report).
2. **Files.** New `web/_progress.py`, `templates/progress.html`; split into partials (`_progress_*.html`) before any
   file reaches 300 lines. Page frame as v1's card page in v2's wide shell.
3. **Section A, Goals.** Draft items 5 to 9. Data from `athletes.coach_profile()`. One `.gcard` per goal, the grid
   wraps. Figure goals: label, target, current stored value with unit, optional `by` date, one neutral line
   ("12 W to go", "Reached"; `weight` direction follows whether the target is below or above now); tap opens the
   Figure history with the dotted target line. FTP goal also shows the estimated FTP from rides, labelled as such.
   Event goals: name, date, neutral countdown ("18 weeks away"); tap opens that month on the Calendar. General and
   `other` goals: own words and optional date, not clickable, no chart. **Edit goals** opens **Coach chat**, not a
   Settings form. Empty state: "No goals set yet. Tell the coach what you are aiming for." with the same Coach link.
4. **Section B.** Draft items 10 and 11: 4-week consistency card (from Item 2) or the 4-week riding fallback; Year to
   date, cycling (distance headline; time, climbing, rides underneath) and All sports (total time with a per-sport
   line, or a `Cycling | All sports` switch). History starts 90 days before sign-up (`sync/_work.py:16`): where the
   first stored day is after 1 January, YTD says `since <first stored day>`.
5. **Section C.** Draft items 12 to 15, `.activity-row` style rows as the draft says, newest first, each row opens
   `/activities/<id>`. No dismiss buttons, no badges, no streaks, no confetti, no red "missed" marks.
6. **Section D, Power records.** Draft items 16 and 17: the table from `dataprofile` with the **real 21 durations**,
   columns Duration, **All time**, 90 days, 6 weeks, Real effort, keeping today's "(best real watts)" note. The All
   time column is labelled **"since your first stored day"** (JP 16 Dec). Record dates link to
   `/activities/<activity_id>`. Optional `Table | Curve` switch using the Activity page's curve pattern. **No table, no
   typing form and no import for older Garmin bests** (draft section 5, JP 16 Dec); build nothing for them.
7. **Section E, What your rides show.** Draft items 19 to 22. Move `rider.html` content. Add to the Aerobic panel
   exactly two rows: **Z2 block EF (6 weeks)** with its block count, and **Latest durability** (watts, duration,
   kJ/kg step, date). Data already stored (`dataprofile/_parts.py` `z2_block_ef_6w`, `z2_blocks_6w_n`,
   `durability_latest`); this is `rider.html`/template only. The mockup's "(easier week)" note and "(20-min test)"
   after FTP are **not** carried over. Tap a figure to open a history only where one exists (FTP, CP, VO2 max, EF,
   fitness line, durability, and the three new ones); steady rides, drift, block EF and watts at set HR in W are not
   clickable. Deeper tables in a `<details>` "More from what the coach reads", open on laptop, closed on phone.
8. **Pop-up text:** the app's existing figure guide text only (draft item 20). The mockup's pop-up wording is not used.
9. **Styles, mockup first (draft section 2, JP 16 Dec).** Copy the mockup's classes `goal-grid`, `goal-target`,
   `win-row` (`win-body`, `win-meta`, `win-ride`, `win-detail`), `profile-cols`, `rec-link`, `disclosure-panel` from
   `mockups.css` into `cyclotron/web/static/style.css` as **one block headed `/* Progress page styles (from the
   mockup) */`, with nothing else mixed in**. Use v2's existing tokens only. Copy nothing else from the mockup CSS (no
   Activity-page classes). JP reviews the page running; a later switch to the regular styles is a separate small
   change that touches only that block and the templates. This knowingly departs from rules.md item 11 for this page by
   JP's decision; do not re-open it.
10. Tests: `/progress` renders for an athlete with no data, with goals only, with a plan, with no plan (fallback);
    `/settings/rider` redirects and the Settings row is gone; menu order; Edit goals link goes to Coach chat; goal
    with no number; goal with many cards; `weight` goal direction; `other` goal; YTD per sport and the `since` date;
    the 21 durations appear in order; All time header text; no "break" word on the page; Aerobic panel has both new
    rows; each clickable figure has a history and the others do not link.

## Rules that apply (all of rules.md; the ones that bite here)
- Files at most **300 lines** (150 for `api.py`); the size test (`tests/test_file_sizes.py`) covers Python, templates,
  tests and tools. Report any file above 280. `style.css` is already over 1,200 lines and is not under that test; do
  not split it in this task.
- Modules talk only through `api.py`; `lint-imports` must show 6 contracts kept, 0 broken. If a contract blocks you,
  stop and report to JP; never relax one (rules.md item 12).
- No invented numbers, labels or names. Unknown means say unknown.
- Checks before handover, from the repo root: `ruff format .`, `ruff check .`, `lint-imports`, `pytest -q`. Run them
  all and put the real outputs in the report. After a failure re-run only what failed while fixing, then everything once.
- **Version bump rule:** this adds a page, so it is a minor release: bump `2.1.1` to `2.2.0` in both `pyproject.toml`
  and `cyclotron/platform/api.py` in the last commit (`tests/test_version.py` fails if they differ). This is Claude's
  choice following 2.1.0 for Milestone 2; say in the report if the code says otherwise. Static files are
  content-hashed, so no other bump is needed.
- Click through on a local copy with its own empty data folder (rules.md item 16), at laptop and phone widths: sign
  up, fill `/setup`, open `/progress` with no data, then with stored rides, a goal set through the coach profile, and
  a planned session matched and unmatched; open a goal figure history; follow Edit goals; open `/settings/rider`. No
  console errors, no error pages. Compare the page side by side with the mockup and with v1's card page. Never touch
  JP's real server, and never commit a key, password or JP's data (the mockup's sample data is fictional).
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Handover
1. Report to `docs/reports/progress-page.md`: files read, each item done or not and where, choices made (where wins
   are stripped from the coach package, the `target_value` shape, the old-bundle question in Item 0), commits, real
   check outputs, differences from this file or the draft, what you could not check.
2. Update `docs/TRACKER.md` on your branch: the `progress-page.md` row (built, in the draft PR), report and branch
   rows; tick queue item 6 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full
   `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must
   both appear), numbered "click this, expect that" test steps written from your code, all six checks ticked only if
   true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be
   green. Do not merge anything and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: how the page
   looks with the mockup styles on his real data (and whether to switch to the regular styles), whether the Recent
   wins rows read as honest on his real rides, the YTD and "since your first stored day" wording, and how Edit goals
   plus a stored target number feel with the real coach.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-progress-page.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
