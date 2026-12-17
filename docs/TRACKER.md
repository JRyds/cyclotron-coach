# Tracker: every draft, report and branch (16 Dec 2026)

One place to check. States: **agreed** (JP said yes, not built), **built** (in the live branch), **waiting** (drafted, JP has not picked it up), **dropped**. Updated by Claude whenever something changes.

## Drafts (docs/drafts/)

| File | State | Note |
|---|---|---|
| m1-diary-screens.md | built | Calendar as a diary; live in 2.0.5 |
| one-stop-activity-page.md | built; Activity page merged (PR #3); the 7 extras are built on claude/project-thread-754ybx in a draft PR, with four follow-ups (Bodyweight, % max, Calendar link after save, remembered units); JP approved merging it 15 Dec | Called the Activity page. Review 15 Dec: sound. JP said yes 15 Dec to the 7 extras (W/kg, zone colours, Sets, L/R, Calendar link, kJ/kg + Z2 temperature, climb power/HR); job file docs/gemini/task-activity-page-extras.md |
| progress-page.md | built on gemini/progress-page (v2.2.0, draft PR into rtr81y) | Rewritten 16 Dec with the review fixes and JP's answers (reviews/progress-page-review-16-dec.md). Older personal bests: no table or form, All time labelled "since your first stored day". JP said yes to build 16 Dec; job file docs/gemini/task-progress-page.md |
| m2-planned-sessions.md | built on gemini/m2-planned-sessions (7a26b82); reviewed 16 Dec (sound; Unmatch does not stick, fix in the next build); PR into rtr81y, JP said yes to merge once CI is green | Opus review 16 Dec (docs/reviews/m2-planned-sessions-review-16-dec.md); fixes and JP's four decisions are written into the draft (sections 8 to 14); D3 and traceability.md brought into line. Build starts only on JP's separate yes |
| m3-coach-month.md | rewritten 16 Dec (docs only, PR into rtr81y), JP said yes to Q1-Q4 on 16 Dec; JP said yes to build 16 Dec; slice 1 merged into rtr81y (PR #27, v2.2.2); slice 2 merged into rtr81y (PR #28, v2.2.3); slice 3 merged into rtr81y (PR #29, v2.2.4); slice 4 merged into rtr81y (PR #31, v2.2.5); slice 5 merged into rtr81y (PR #33, v2.3.0); slice 6 built on gemini/m3-slice6 (v2.3.1, draft PR into rtr81y); job files for slices 1 to 6 are docs/gemini/task-m3-slice1.md to slice6.md (one slice at a time, each reviewed and merged before the next) | One or two weeks at a time, each tied to a ride and figure; plan card with one Accept step and a stale-card check; coach told accept/decline; six build slices for Gemini (section 9). Review: docs/reviews/m3-coach-month-review-16-dec.md |
| onboarding.md | agreed 17 Dec (JP yes to all six decisions); clickable mock-up built on gemini/onboarding-mockup (docs/drafts/mockups/onboarding.html), waiting for JP's review before real build | 8-step onboarding, Start again, old-notes rule, 500-character notes, up to 3 goals. Replaces PR 40's task file (closed). Job file docs/gemini/task-onboarding-mockup.md |

## Reports (docs/reports/)

| File | What it is | State |
|---|---|---|
| display-fixes.md | Gemini's 2.0.5 display tidy-up | built (merged in PR #2) |
| m1-diary.md | Gemini's diary calendar build | built (merged in PR #2) |
| figure-guides-check.md | 11 unsourced claims and 9 mismatches in the figure guides | fixes applied in 2.0.5 |
| real-ride-check.md | v2 figures checked against v1 on real rides | indoor NP bug fixed in 2.0.5; Gemini's climb flat-end trimming (ClimbPro recall 12/12) is waiting, unchecked against Garmin |
| m2-m3-drafts.md | Source of the M2, M3, Progress and Activity page drafts | reference |
| progress-and-activity-mockups.md | Mockup report for Progress and Activity page | reference |
| drafts-review-15-dec.md | Claude's review of the 4 weekend drafts | Activity part agreed; Progress, M3 waiting for JP; M2 revised 16 Dec |
| ../reviews/m2-planned-sessions-review-16-dec.md | Opus review of the M2 draft: 4 technical fixes, 4 decisions for JP | done; all applied in the draft |
| activity-page-extras.md | Build report for the 7 Activity extras: files read, each item, checks, differences, unknowns | built, in the draft PR, waiting for review |
| m2-planned-sessions.md | Gemini's M2 build report | built, in the M2 PR |
| ../reviews/m2-build-review-16-dec.md | Claude's review of the M2 build: sound, Unmatch does not stick (medium), sync match ignores coach notes (low) | done |
| activity-page.md | Claude's build report for the Activity page | built, merged in PR #3 (:preview) |
| m2-fixes.md | Gemini's M2 fixes report (Unmatch sticks, sync new rides only, optional Weight on /setup, v2.1.1) | built, in draft PR into rtr81y |
| progress-page.md | Gemini's Progress page build report (15 kJ/kg step, goal histories + target_value, calendar.consistency, Recent wins stripped from coach, /progress page, v2.2.0) | built, in draft PR into rtr81y |
| ../reviews/m3-coach-month-review-16-dec.md | Opus review of the first M3 draft: 3 high, 5 medium findings | done; all applied in the rewritten draft |
| ../reviews/coaching-wording-16-dec.md, ../reviews/coaching-proposals-16-dec.md | Approved coach wording and the reading behind it (copied from the project files) | agreed by JP 16 Dec; built in queue item 7 |
| coach-wording.md | Gemini's coach wording build report (7 approved pieces in methods.md & D2, SSR §11 & §18 sources, 6 tests, +546 words / ~764 tokens, v2.2.1) | built, merged into rtr81y as PR #23 (79f1cc3); Claude's review: project file reviews/coach-wording-review-16-dec.md |
| m3-slice1.md | Gemini's M3 slice 1 build report (`calendar.accept`, `preview`, `Plan`, `window`, `latest_change_id`, conn-level session helpers, 11 new tests, v2.2.2) | built, merged into rtr81y as PR #27 (409509c) |
| m3-slice2.md | Gemini's M3 slice 2 build report (migration `0002_plan.sql`, `_store` supersede & message actions, conversation `card` status, `house.md` + `methods.md`/D2 Q2–Q4 + wording tidy, `EFFORTS["plan"]="high"`, `ACTION_KINDS` + `PLAN_ON = False`, v2.2.3) | built, merged into rtr81y as PR #28 (a31abb0) |
| m3-slice3.md | Gemini's M3 slice 3 build report (`_plan.py`, `_plan_checks.py` + `store_plan_card`, `_plan_part.py` + `house.md` plan shape & basis rule, 6000-token plan reply allowance & `max_tokens` cut-off message, v2.2.4) | built, merged into rtr81y as PR #29 (4d02eec) |
| m3-slice4.md | Gemini's M3 slice 4 build report (hard-ride count fix, atomic `store_plan_card`, `coach.decide` plan & dated test cards, `coach.open_plan`, plan card UI & Calendar band, `tools/seed_plan_card.py`, v2.2.5) | built, merged into rtr81y as PR #31 (8d727b4) |
| m3-slice5.md | Gemini's M3 slice 5 build report (`PLAN_ON = True`, plan cards in Coach chat and ride notes at `suggestions`, `plan` call kind, next-day ride-note real-today fix, D3 §12 fake-client placeholder note, E1 stale-card Decline, E2 dated test `Stale`, v2.3.0) | built, merged into rtr81y as PR #33 (7e8abe8) |
| m3-slice6.md | Gemini's M3 slice 6 build report (`Plan ahead` button on Calendar, `POST /calendar/plan-ahead`, `coach.new_plan_thread`, planning chat heading & help line, `Plan ahead: <first words>` titles in `coach.chats`, v2.3.1) | built on gemini/m3-slice6, draft PR into rtr81y waiting for Claude's review |
| plan-workout-wording.md | Gemini's report for the plan workout wording fix (v2.3.2): `<workout>` format + worked JSON example in `house.md` (+236 words / ~330 tokens), plain item-tag message in `_plan_checks.py`, 4 new tests | built on gemini/plan-workout-wording, draft PR into rtr81y waiting for Claude's review |
| plan-fixes.md | Gemini's report for plan-fixes (v2.4.0): parts A–H (coach voice/text, 3-minute rule for every step, voice/size/hard-session checks, 42-day lookback & ftp_check, Settings FTP line, plan card/zone chart/plain names/compact Calendar band/missed excluded, CP hidden filter/profile form/ERG fallback, refused calls & totals in What the coach saw + event log kind) | built on gemini/plan-fixes, draft PR into rtr81y waiting for Claude's review (not done until a real Plan ahead call passes) |
| plan-ask-first.md | Gemini's report for ask-first planning (v2.4.1): Parts A–D (ask-first `questions` vs `action`, coach wording +149 words / ~200 tokens, non-ERG distance/calorie refusal, double-refusal token log line, D2 VO2 target proposal, paragraph display confirmed) | built on gemini/plan-ask-first, draft PR into rtr81y waiting for Claude's review (not done until a real Plan ahead call passes) |
| onboarding-mockup.md | Gemini's report for the clickable onboarding mock-up (12 HTML pages + shared CSS/JS in docs/drafts/mockups/, 18/18 click-through at 1280 px & 390 px, no app code changed) | built on gemini/onboarding-mockup, pushed to origin (no `gh` CLI; Claude opens draft PR) |

## Queue in docs/HANDOFF.md (section 5)

| Item | State |
|---|---|
| 4a. Milestone 2 part 1 (calendar module and Workout Builder) | built by Gemini (11cc3f5, 28a2329) |
| 4b. Milestone 2 part 2 (planned-session screens) | built by Gemini (facbf08, a9aae21, 148bc86, 7a26b82); JP signed off the screens 16 Dec |
| 5. M2 fixes | built by Gemini on gemini/m2-fixes (v2.1.1): Unmatch sticks, sync matches only newly stored rides, optional Weight (kg) on /setup; draft PR into rtr81y waiting for Claude's review |
| 6. Progress page | built by Gemini on gemini/progress-page (v2.2.0): 15 kJ/kg step + PROCESSING_VERSION 7, goal histories + target_value, calendar.consistency(), Recent wins (stripped from coach), /progress page + menu + /settings/rider redirect; draft PR into rtr81y waiting for Claude's review |
| 7. Coach wording (v2.2.1) | built by Gemini on gemini/coach-wording (v2.2.1): 7 approved pieces in methods.md & D2 (Option A, +546 words / ~764 net tokens), SSR §11 & §18 sources, 6 tests in test_methods_text.py; reviewed 16 Dec (sound), merged into rtr81y as PR #23 on JP's "merge" |
| 8. M3 slice 1 (`calendar.accept`, `preview`; v2.2.2) | built by Gemini on gemini/m3-slice1 (v2.2.2) and merged into rtr81y as PR #27 (409509c) |
| 9. M3 slice 2 (v2.2.3) | built by Gemini on gemini/m3-slice2 (v2.2.3) and merged into rtr81y as PR #28 (a31abb0) |
| 10. M3 slice 3 (v2.2.4) | built by Gemini on gemini/m3-slice3 (v2.2.4) and merged into rtr81y as PR #29 (4d02eec) |
| 11. M3 slice 4 (v2.2.5) | built by Gemini on gemini/m3-slice4 (v2.2.5) and merged into rtr81y as PR #31 (8d727b4) |
| 12. M3 slice 5 (v2.3.0) | built by Gemini on gemini/m3-slice5 (v2.3.0) and merged into rtr81y as PR #33 (7e8abe8) |
| 13. M3 slice 6 (v2.3.1) | built by Gemini on gemini/m3-slice6 (v2.3.1): `Plan ahead` button on Calendar (`POST /calendar/plan-ahead`), `coach.new_plan_thread`, planning chat heading & help line, `Plan ahead: <first words>` chat titles; draft PR into rtr81y waiting for Claude's review |
| 14. Plan workout wording (v2.3.2) | built by Gemini on gemini/plan-workout-wording (v2.3.2): `<workout>` format + worked JSON example in `house.md` (+236 words / ~330 tokens), plain item-tag message in `_plan_checks.py`, 4 new tests; draft PR into rtr81y waiting for Claude's review (not done until a real Plan ahead call on JP's server yields a card) |
| 15. Plan fixes (v2.4.0) | built by Gemini on gemini/plan-fixes (v2.4.0): parts A–H (30 agreed items from first real plan); report in docs/reports/plan-fixes.md; draft PR into rtr81y waiting for Claude's review (not done until a real Plan ahead call passes Claude's check) |
| 16. Ask first, then plan (v2.4.1) | built by Gemini on gemini/plan-ask-first (v2.4.1): Parts A–D; report in docs/reports/plan-ask-first.md; draft PR into rtr81y waiting for Claude's review (not done until a real Plan ahead call passes) |
| 17. Onboarding mock-up | built by Gemini on gemini/onboarding-mockup (12 clickable HTML pages in docs/drafts/mockups/, 18/18 click-through at 1280 px & 390 px); report in docs/reports/onboarding-mockup.md; pushed to origin (Claude opens draft PR); real build waits for JP's approval |

## Later items (not built)

| Item | State | Note |
|---|---|---|
| Coach wording tidy | built on gemini/m3-slice2 (v2.2.3, draft PR into rtr81y) | In `cyclotron/coach/methods.md` and `docs/d2/coaching-methods.md`: "next to hard rides" became "next to rides with Above threshold work"; "reviews of heavy lifting" became "a review of heavy lifting" (only one review was read in full). Updated `cyclotron/coach/tests/test_methods_text.py` (exception removed) |
| This week's rides with intensity band in the coach package | updated in `_plan_part.py` on gemini/m3-slice4 (v2.2.5, attached in slice 5) | `plan_part` sends `this_week_above_threshold_rides`: power + FTP rides count when `cycling.efforts` has a `vo2max` or `anaerobic` effort (30 s power >= 95% FTP for >= 60 s, avg > 105% FTP; sprints excluded); rides without power/FTP count when HR `bands.above_s >= 60` s (`EFFORT_MIN_S`, >= 90% max HR); `null` when no ride this week has either figure (our own 60 s / 105% rule; Stöggl and Sperlich 2015 sources only the ~2 hard sessions/week guide in `methods.md` 67 and 130) |

## Branches

| Branch | State |
|---|---|
| gemini/onboarding-mockup | onboarding mock-up (Gemini, docs and mock-up only): pushed to origin (6864dfb, 0164355, 71b78c3, 4158596 + report/docs commit); no `gh` CLI on local machine, Claude opens draft PR into rtr81y |
| claude/project-thread-3p94in | old task file for the structured profile (PR 40): closed, superseded by docs/drafts/onboarding.md; branch could not be deleted from the cloud session |
| gemini/plan-ask-first | ask-first planning build (Gemini, v2.4.1): Parts A–D (`Reply.questions` vs `action`, coach wording +149 words, non-ERG distance/calorie refusal, double-refusal token log line, D2 VO2 target proposal); draft PR into rtr81y waiting for Claude's review |
| claude/project-thread-x9yfn5 | docs only: job file docs/gemini/task-plan-ask-first.md, HANDOFF item 16, tracker rows; PR into rtr81y |
| gemini/plan-fixes | plan fixes build (Gemini, v2.4.0): parts A–H (coach voice/text, 3-minute rule for every step, voice/key/200-word/size/hard checks, 42-day lookback & ftp_check, Settings FTP line, plan card/zone chart/plain names/compact band, CP hidden filter/profile form/ERG fallback, refused calls & totals on What the coach saw); draft PR into rtr81y waiting for Claude's review |
| gemini/m3-slice6 | M3 slice 6 build (Gemini, v2.3.1): `Plan ahead` button on Calendar (`POST /calendar/plan-ahead`), `coach.new_plan_thread`, planning chat heading & help line, `Plan ahead: <first words>` titles in `coach.chats`; draft PR into rtr81y waiting for Claude's review |
| claude/project-thread-ciu60m | docs only: job file docs/gemini/task-plan-fixes.md, HANDOFF queue item 15, this tracker; PR into rtr81y |
| claude/project-thread-nn8mdo | docs only: job file docs/gemini/task-plan-workout-wording.md, HANDOFF queue item 14, this tracker; PR into rtr81y |
| gemini/plan-workout-wording | plan workout wording build (Gemini, v2.3.2): `<workout>` format + worked JSON example in `house.md`, plain item-tag message in `_plan_checks.py`, 4 new tests; draft PR into rtr81y merged into rtr81y as PR #36 (1a0976a) |
| gemini/m3-slice5 | M3 slice 5 build (Gemini, v2.3.0): `PLAN_ON = True`, plan cards in Coach chat & ride notes at `suggestions`, `plan` call kind, next-day ride-note real-today fix, D3 §12 placeholder note, E1 stale-card Decline, E2 dated test `Stale`; merged into rtr81y as PR #33 |
| gemini/m3-slice4 | M3 slice 4 build (Gemini, v2.2.5): E1 hard-ride count, E2 atomic `store_plan_card`, `coach.decide` plan & dated test cards, `coach.open_plan`, plan card UI & Calendar band, `tools/seed_plan_card.py`; merged into rtr81y as PR #31 |
| gemini/m3-slice3 | M3 slice 3 build (Gemini, v2.2.4): `_plan.py`, `_plan_checks.py` + `store_plan_card`, `_plan_part.py` + `house.md` plan shape & basis rule, 6000-token plan reply allowance & `max_tokens` cut-off; merged into rtr81y as PR #29 |
| gemini/m3-slice2 | M3 slice 2 build (Gemini, v2.2.3): migration `0002_plan.sql`, `_store` supersede & message actions, conversation `card` status, `house.md` + `methods.md`/D2 Q2–Q4 + wording tidy, `EFFORTS["plan"]="high"`, `ACTION_KINDS` + `PLAN_ON = False`; merged into rtr81y as PR #28 |
| gemini/m3-slice1 | M3 slice 1 build (Gemini, v2.2.2): `calendar.accept`, `preview`, `Plan`, `window`, `latest_change_id`, conn-level session helpers, 11 new tests; merged into rtr81y as PR #27 |
| claude/project-thread-5ri2lv | docs only: job files docs/gemini/task-m3-slice1.md to slice6.md (Milestone 3 build slices), HANDOFF queue items 8 to 13, these tracker rows; PR into rtr81y |
| claude/project-thread-yf049h | docs only: M3 draft rewritten (docs/drafts/m3-coach-month.md) + Opus review copied to docs/reviews; PR into rtr81y, waiting for JP's merge |
| claude/project-thread-33yhrg | docs only: drafts review; its content is now in rtr81y via PR #4, branch done |
| claude/project-thread-fj5yvg | PR rules check in CI, PR #4, merged into rtr81y |
| claude/project-thread-qyoqlm | stricter PR rules (required Test steps, both handover files) and content-hashed static URLs; PR into rtr81y, merged (PR #6) |
| claude/zones-switch | Zones removed from the Stats Power and Heart rate switches (JP's yes 16 Dec); kept in Chart settings with a one-line note; PR into rtr81y, merged (PR #7) |
| claude/chart-stats-switches | Chart settings: W / Zones and bpm / Zones only; Stats W / W/kg and bpm / % max on their own; chart pop-out shows both values (JP's yes 16 Dec); PR into rtr81y, waiting for JP's merge |
| claude/remove-zones-note | removes the "Zones colours the line by zone." line from Chart settings (JP 16 Dec); PR into rtr81y, waiting for JP's merge |
| claude/efforts-climbed | Efforts table on the Activity page gets a Climbed (m) column from the stored climbed_m (JP's yes 16 Dec); PR into rtr81y, waiting for JP's merge |
| claude/project-thread-bisko8 | docs only: M2 draft revised with JP's four decisions of 16 Dec, D3 and traceability.md aligned, review copied in; PR into rtr81y, waiting for JP's merge |
| gemini/m2-fixes | M2 fixes build (Gemini, v2.1.1): Unmatch sticks, sync new rides only, optional Weight on /setup; reviewed 16 Dec (sound); Weight history line fixed by Claude on JP's yes; PR #16 into rtr81y, waiting for JP's merge |
| gemini/progress-page | Progress page build (Gemini, v2.2.0), reviewed 16 Dec by Claude (sound); merged into rtr81y as PR #19 on JP's "merge" |
| claude/project-thread-mhyp3a | docs only: job file docs/gemini/task-coach-wording.md, wording and proposals copied into docs/reviews/, HANDOFF queue item 7 and this tracker; PR into rtr81y, waiting for JP's merge |
| gemini/coach-wording | coach wording build (Gemini, v2.2.1): 7 approved pieces in methods.md & D2 (Option A, ~764 net tokens), SSR §11 & §18 sources, tests; merged into rtr81y as PR #23 |
| gemini/setup-weight | Make Weight required on /setup with no extra explanation text (JP confirmed 16 Dec); merged into rtr81y via claude/project-thread-v6zs7s (TRACKER clash and weight lines in screens.md and technical-design.md fixed) |
| gemini/m2-planned-sessions | Milestone 2 build (Gemini), 7a26b82; merged into rtr81y as PR #12 |
| claude/project-thread-i90w15 (3rd PR) | Add to Calendar on the workout page returns to the Calendar; version 2.1.0 in pyproject.toml and platform/api.py with a test that they agree (JP's yes 16 Dec); PR into rtr81y |
| claude/project-thread-i90w15 (2nd PR, merged #13) | Create a Workout from a day's + panel saves, schedules on that day and returns to the Calendar (JP's yes 16 Dec); PR into rtr81y |
| claude/project-thread-i90w15 | M2 build + TRACKER update + review file; PR into rtr81y |
| claude/project-thread-z1r7fc | docs only: job file docs/gemini/task-m2-fixes.md + HANDOFF queue item 5 + this tracker row; PR into rtr81y, waiting for JP's merge |
| claude/project-thread-754ybx | the 7 Activity page extras (draft PR into rtr81y), not merged |
| claude/project-thread-qpuq3f | job file for the 7 Activity extras (docs/gemini/task-activity-page-extras.md), copied into rtr81y |
| claude/project-thread-qro3b7 | Activity page, PR #3, merged into rtr81y |
| claude/project-thread-rtr81y | live branch (:preview), has 2.0.5 + diary (PR #2), Activity page (PR #3), PR rules check (PR #4) |
| claude/project-thread-qf24xv | same commit as rtr81y (release thread) |
| gemini/display-fixes | built, merged into rtr81y |
| gemini/m1-diary | built, merged into rtr81y |
| claude/project-thread-h5ssol | old design docs (D3 review), not live |
| claude/project-thread-jkmdvi | old (10 Dec), not live |
| claude/project-thread-s9esd3 | old D2 docs, not live |
