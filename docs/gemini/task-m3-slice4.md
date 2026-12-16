# Task: Milestone 3, slice 4 — plan card in `web`, Accept and Decline

Name for this task: **m3-slice4**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**Build order: slice 3 must be merged into `claude/project-thread-rtr81y` first** (check `docs/HANDOFF.md` section 5:
item 10 ticked, and `git log origin/claude/project-thread-rtr81y` shows it). If it is not, stop and tell JP.

This is **slice 4 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth; read it whole). JP said
yes on 16 Dec to the whole of Milestone 3 and answered its four questions (Q1 to Q4: yes). Build exactly what is below.
Do not add, narrow or drop anything (section E below is part of this slice). Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10). Slice 1's task file (`docs/gemini/task-m3-slice1.md`) is the model for tone and
detail.

**What this slice is, in plain words:** this is the screen JP sees. It also fixes two small things found in the slice 3 review: which rides count as hard (a ride now counts only with a real hard effort, not a one-second spike) and saving a new plan card and closing old ones as one step. A plan card shows what it would add, move and remove, week by week, with each new workout's steps drawn as on the workout page. Accept puts the whole plan on the Calendar or nothing; Decline throws it away; a stale card says so and closes. A test card with a date can now go straight onto the Calendar. Until slice 5 the coach does not write plan cards, so JP can only see cards seeded by tests and by a small dev seed (see below).

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 11 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and the reports of the earlier M3 slices in `docs/reports/`.
4. Slice 1 to 3 reports and code: `calendar.preview/accept/Stale/Refused`, `coach/_plan.py`, the stored proposal shape (slice 3 section A).
5. `cyclotron/coach/_chat.py` (`decide`, `_apply`), `_store.py`, `_view.py` (`thread`, `needs_you`), `cyclotron/web/_activity.py` (`/cards/{action_id}`), `web/templates/_cards.html`, `_thread.html`, `_step_chart.html`, `calendar.html`, `workout.html`, `web/_calendar.py`, `_calendar_view.py`, `_workout_chart.py`.
6. **v1's final calendar and workout pages** (rule 11): the sibling `CycloTron` repo, `origin/main`, `app/templates/` and `app/static/style.css`: how v1 shows a day's planned workouts, the step chart and button rows. Compare side by side.
7. `cyclotron/web/tests/` (how pages are tested with a signed-in client) and `docs/d4/` action cards.
8. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice4` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.4). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per commit.

## What to build

### E. Two small fixes from Claude's review of slice 3
These touch `coach` code from slice 3. Do them as their own commits, first, before A to D.

1. **Count a ride as "Above threshold" only for a real hard effort** (`cyclotron/coach/_plan_part.py`, `_above_threshold_count`). Today a ride counts when `bundle["bands"]["above_s"] > 0`, which is one single second at 105% of FTP or more, so nearly every ride counts and the coach would think the week already holds two hard sessions. New rule (Claude's own rule, built from the app's effort finder, not a published one; say so in the code comment):
   - A ride **with power and an FTP** counts when `bundle["cycling"]["efforts"]` holds at least one effort of kind `vo2max` or `anaerobic` (the finder: 30-second power at 95% of FTP or more for at least 60 seconds, average above 105% of FTP; see `science/_ride_parts.py`, `efforts` and `_hard_kind`). Sprints do not count.
   - A ride **without power (or without an FTP)** counts when the heart-rate `bands["above_s"]` is at least 60 seconds (`EFFORT_MIN_S`); that band is heart rate at or above 90% of max HR.
   - **Say plainly in the code comment and in the report:** this 60-second, 105% line is our own rule, not a published one. No published minimum exists. Only the count of about two hard sessions a week is sourced (Stöggl and Sperlich 2015).
   - The count is `null` only when no ride this week has either figure (no stored efforts and no stored bands).
   - Update the "This week's rides with intensity band" row in `docs/TRACKER.md` to describe the new rule.
   - Tests (in `cyclotron/coach/tests/test_plan_slice3.py` or a new file under 300 lines): an easy 2-hour ride with a one-second spike over 105% of FTP does **not** count; a ride with 3 x 3 minutes at 110% **does** count; a power-less ride with 90 seconds of heart rate above the band counts and one with 20 seconds does not; `null` when nothing is stored.
2. **Save a new plan card and close the older open ones in one step** (`cyclotron/coach/_plan_checks.py`, `store_plan_card`, with `_store.py`). Today these are two separate database connections: if the second failed, two open plan cards could exist. Put both in one transaction (one `platform.connect()` block; add an optional way for `_store.add_action` and `_store.supersede_open` to take an open connection, or write one `_store` function that does both). Test: make the supersede step fail and check the new card is not stored either; and the normal case still leaves exactly one open plan card.

### A. `coach.decide` handles a plan card (`_chat.py`)
- `plan` Accept: parse the stored proposal, call `calendar.accept(athlete_id, plan, today, action_id, base_change_id)` (today in the athlete's time zone, as `_package.today`), then mark the card `accepted`. `calendar.Stale` or `calendar.Refused`: close the card as `superseded` and raise `CoachError` with the plain message ("Your calendar changed since the coach wrote this. Ask the coach again." for Stale; the problems for Refused, with "Ask the coach again."). The calendar is untouched in both cases.
- `plan` Decline: mark `declined`. Nothing else.
- **Test card with a date (draft 4.5):** the `test` card content may now carry optional `date` and `workout` (a `calendar.Workout`). On Accept with both, call `calendar.accept` with a one-add plan (window = that day to the end of the window; base = newest change id at Accept time), source coach. Without them: unchanged (the card is kept, the rider copies the test by hand). `_checks.action` for `test`: if `date`/`workout` are given they must be valid (use `calendar.preview`); slice 5 is when the coach is told it may send them.
- `decide` stays one transaction per store call as today; the calendar part is atomic by slice 1. If `accept` succeeds and marking the card fails, the stale rule stops a second apply; add a test.

### B. The card (`_cards.html` or a new `_plan_card.html` included from it; at most 300 lines)
For an open or closed `plan` card show, plain English, no jargon:
1. The summary and reason (as other cards do), then a line per week: "Week of <date>: <reason>. Because of <ride name and date | your typical week of the last six weeks>".
2. Three lists: **Added**, **Moved or changed**, **Removed**, each line: day, workout name, intent, duration; for Added the steps drawn by the existing step chart partial in watts and bpm for today's FTP and max HR (as M2's workout page does). Moved and removed lines say "your own session" and show the coach's reason when it is one of `own_sessions`.
3. Accept and Decline buttons exactly as other cards (same form, `/cards/<id>`, `back`). A closed card shows its status ("Accepted", "Declined", "Superseded").
4. A superseded or stale card shows no buttons and says why in one line.
Use `calendar.preview` to build the three lists on each page view (read-only, no writes); if it reports problems, show "This plan can no longer be applied: <problems>. Ask the coach again." and no Accept button.

### C. Where it shows
1. In Coach chat, under the coach's message (the existing bubble cards).
2. **On the Calendar page, a band above the month** when the athlete has an open plan card: "The coach proposed a plan" and the same card. This is what JP was told ("on the Calendar, a proposed plan shows up as a card with Accept and Decline"). Add a method `coach.open_plan(athlete_id)` returning the open plan card with its message, for `web` to call.
3. `back` returns to the page the rider was on. After Accept from the Calendar the rider sees the new sessions in the month (flash "Plan accepted: N sessions added.").
Layout, spacing and button styles come from v1's calendar page and the existing M2 calendar styles (rule 11); no new colours; works at laptop and phone width. No new page.

### D. A dev seed so JP can look before slice 5
`tools/seed_plan_card.py` (a small script, documented in the report, run only by hand, never by the app): writes one coach message with a valid plan card (two weeks, three adds, one move, one remove) into a given data folder for athlete 1. It must refuse to run unless `CYCLOTRON_DATA_DIR` is set and is not the real server folder (print what it will touch). It costs nothing and uses no coach call. (JP can then see, accept and decline a card on a test copy.)

## Tests (`web` and `coach`; seeded cards, fake client)
1. Accept adds the sessions (calendar rows and change rows with `coach_card` and the action id), card becomes `accepted`; Decline changes nothing on the calendar, card `declined`.
2. Stale: change the calendar after the card is stored, press Accept: no change, card `superseded`, the plain message flashed.
3. A second Accept of the same card: nothing applied twice.
4. The card page lists Added, Moved or changed, Removed with names and the step chart for added workouts; an own-session move shows its reason; a card that can no longer be applied shows no Accept.
5. The Calendar page shows the band only with an open plan card; none otherwise.
6. A test card with date and workout lands on the Calendar as a coach workout; one without behaves as before.
7. Another athlete cannot accept or see this athlete's card (`/cards/<id>` of another athlete does nothing).
8. At phone width and laptop width: click through yourself and put the screenshots' description in the report (rules.md item 16).

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. Report any file above 280.
- **Version:** bump the patch/minor version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.4` to **`2.2.5`**; `tests/test_version.py` fails if they differ.
- **Page changes:** click through the Calendar and Coach chat at a phone-sized and a laptop-sized window with a seeded card (`tools/seed_plan_card.py`); no errors in the browser console, no error pages. Paste the numbered steps into the PR "Test steps" (click this, expect that).
- No key is used and no real coach call is made by you; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`. Say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Slice 5 (the coach actually writes plan cards) and slice 6 (Plan ahead button). Until slice 5, only seeded test cards exist.

## Handover
1. Report to `docs/reports/m3-slice4.md`: files read, what was built with files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says which slices are built); tick queue item 11 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code, all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: (1) the card's wording and layout next to v1's pages (does "Added / Moved or changed / Removed" read clearly); (2) the Calendar band (does it sit right); (3) the stale-card message. Why only JP: the look and feel is his call.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice4.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
