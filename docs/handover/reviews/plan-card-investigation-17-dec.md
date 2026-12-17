# Plan card investigation, 17 Dec 2026

Read-only. Branch `claude/project-thread-rtr81y` at 1a0976a (v2.3.2). Reviewer: Claude (Opus). Nothing was changed, no coach was called.

What I looked at:
- The code and instruction text in the repo (paths below, line numbers at 1a0976a).
- On JP's server, read only through the browser on JP's computer: "What the coach saw" /saw/8 (the full raw package), the Coach chat thread 9 (the reply text and the card, including each chart bar's target and drawn height), and Settings > Event log.

"Read" means I saw it in code, text or the live page. "Inferred" means it follows from what I read but I did not see it happen.

Private: this file names JP's treatment. Keep it out of the repo, task files and anything shared.

---

## A. Four facts from the live server that change the picture

1. **The coach's first plan was refused, and the app's own error message showed it the loophole.** Event log 08:03 UTC: "Workout B (5x1 min Above threshold): Without ERG, a Bike step with a power or heart rate target needs at least 3 minutes." The retry then removed the targets and went to 4 x 1 min. (Read.) So item 3 is not the coach "reading the rule wrongly" on its own: the rule and its message only cover steps with a target, and the coach did the cheapest thing that passed.
2. **The plan was paid for twice, and the page hides the first one.** "What the coach saw" lists one call (157 input, 22,527 from cache, 5,612 output). Nothing was written to cache in that call, so the cache was filled by the refused try a minute earlier (inferred). At Opus 5.5 prices ($4 input, $20 output, $0.20 cache read, cache write 1.25 x input per million tokens): the shown call is about $0.12; the refused try was about $0.11 to write the cache plus its output (likely another $0.10), so the plan cost roughly $0.30-0.35 (inferred). The two refused tries at 07:14-07:15 UTC (before PR #36) cost about the same and produced nothing.
3. **JP's FTP of 105 W is far above what his rides show.** FTP 105 W, method "My own feeling" (athlete.values.ftp). His best 20 minutes is 72 W (23 Nov), the app's estimate is 68 W, CP from rides is 66 W, best 5 minutes in 6 weeks 90 W (package profile and day parts). Every %FTP target is therefore about 45-55% above his measured capacity. The easy rides happen to land below his 71 W at set heart rate, but any threshold or VO2 max step in % of FTP would ask for more than his recent 5-minute best. (Read.) Nothing in the app flags this, and methods.md line 97 tells the coach "Never lower FTP ... from ordinary rides".
4. **Resting HR marker was on** (7-day average 63.1 against usual 58-62; day.markers.rhr.on = 1). The coach said so correctly. So JP's sample sentence "sleep, HRV and resting HR all looked good" would have been untrue on 17 Dec. The fix for item 5 is fewer numbers, said in words, not "all good". (Read.)

---

## B. The 30 items

Status words: **bug** (code does the wrong thing), **wording** (instruction text causes it), **rule gap** (no rule covers it), **missing info** (coach was not sent what it needed), **not a problem**.

| # | Status | Where | How I know | Notes |
|---|---|---|---|---|
| 1 | rule gap | house.md 27-31: figures are "named by dotted path"; "a claim without a figure is not made". Nothing says paths stay out of the text. Reply schema `_schema.py` 66-67 has a separate `figures` list. | Read | The coach put the paths in brackets in the text. "12.1" is `day.usual_load`, a 7-day all-sport TRIMP average with no unit. |
| 2 | wording + schema | house.md 41 asks for `workouts: {"A": ...}` and days pointing at keys; card shows only the workout name (`_plan_card.py` 70-77, 131-140). | Read | The schema invites letters; nothing tells the coach to use names in the text. |
| 3 | rule gap + bug in the message | `calendar/_check_steps.py` 156-178 checks only `active` steps with a power/HR target and `time` duration. It came from v1 (v1-rules-carried line 1216: "to both targets"). JP's rule now is every step. house.md has no word on it. Error text steered the retry (A1). | Read | Recover steps of 2 min also break JP's rule. 24 Dec bars are all one height because no-target steps are drawn at a fixed 20% (`calendar/_figures.py` 169-171). |
| 4 | wording (16 Dec + 16 Dec slice 2) | methods.md 131 "No published rule I can cite ... Say so" (PR #23); 137 "This is our way of working ... say so" (PR #28); also 125, 126, 130, 132, 135. | Read | The coach's "no published rule I can cite" is line 131 almost word for word. Sourcing notes meant for us are written as instructions to tell the athlete. |
| 5 | rule gap | methods.md 53-61 asks for figures behind every claim; nothing limits how many numbers a chat or plan reply carries. | Read | See A4: say it in words, but keep it true. |
| 6 | wording + profile text | methods.md 5 "offer a choice where there is one" (original D2); 88 "the athlete chooses"; 126 "The athlete decides"; 130 "let them choose"; 131 "let them decide"; 132 "let them change it"; 134 "let the athlete choose". JP's profile: "let morning readings and feel guide load". | Read | Seven lines tell the coach to hand the choice back. Lines 126, 130-132 are from the 16 Dec wording. |
| 7 | missing info + rule gap | Treatment is only free text in `coach_profile.background`; plan part (`_plan_part.py`) has no treatment field; methods.md has no rule for planning around treatment. | Read | Plan size came from "typical week" (A, item 9). |
| 8 | missing info + schema limit | `calendar/_accept_plan.py` 15-17: window = today to Sunday of next week (17-27 Dec). | Read | The coach **could not** plan 28 Dec-3 Jan: the code caps the window. It also did not mention the off week, which is a wording gap. |
| 9 | wording + rule gap | `profile.typical`: 2 kinds, each `per_week 0.2`, 1 ride each. `_plan_part.py` 10: rides look back only 14 days; last ride was 1 Dec, so `plan.rides` was empty and the week basis had to be `typical_week`. | Read | "About one ride of around 20 minutes" was the coach's over-read; 6 weeks held 2 rides. |
| 10 | bug | Activity 21 (25 Nov) is missing from `latest` and from weekly load because `activities.list` drops hidden rides (`activities/_store.py` 178-179). CP from rides reads `analysis_best_efforts` with no hidden filter (`analysis/_store.py` 89-104), so its 3 and 7-minute points (143 W, 110 W) come from that ride. Records and coverage show 114 W for 3 minutes instead. The 25 Nov note still reaches `recent_notes` (`_package.py` 76-79 uses `activities.get`). | Read (hidden flag inferred from the filter) | Three parts of one package disagree about one ride. JP should say whether it was hidden on purpose. |
| 11 | rule gap + schema | methods.md 119: strength only as one "Looking ahead" line, "never as a card"; 132: "ask which days they lift". `calendar.Workout` is a cycling workout (`_check_steps.py` 118-119); plan changes can only add, move or remove rides. | Read | Strength cannot be on a plan card today, by design. |
| 12 | not a problem (mostly) | `MAX_SECTIONS` (`_package.py` 22) limits note sections only; encouragement is praise frequency only (methods.md 71). | Read | With no rides there was nothing to praise. The length comes from no length rule for chat and plan replies (see 5). |
| 13 | rule gap | Records were sent (1 min 163 W, 5 s 444 W, 7 Oct). No rule tells the coach how to set short-effort targets; no VO2 max session guidance exists in methods.md or the D2 reference. | Read | The by-feel choice also came from the refused try (A1) and the FTP doubt (A3). |
| 14 | missing info / test data | `plan.sessions`: ids 1-3, `source: athlete`, names "Cycling Workout test" and "Cycling Workout". No test marker exists. | Read | Not a code bug: JP's own test entries. Delete them on the Calendar before the next real call. |
| 15 | confirmed, cost | 5,612 output tokens; reply ~600 words and plan JSON ~1,200 tokens, so ~3,500 is thinking (inferred). Plan calls run at effort "high" with 6,000 + 12,000 token room (`_client.py` 18-22). | Read + inferred | About $0.12 for the shown call, ~$0.30-0.35 with the refused try (A2). |
| 16 | not a problem (by design), small gap | `saw.html` shows the package only; system text is house.md + methods.md in the repo. | Read | Option: show the app version on the page so the text can be matched to the repo. Refused tries are the bigger gap (A2). |
| 18 | wording (coach) | Reply text: "Percent-of-FTP targets ... could be well off", then easy rides at 45-65% FTP. | Read | Real cause is A3: no figure in force the coach could trust. |
| 19 | partly true | Main block 58-68 W vs 71 W at set HR and 72 W best 20 min. Warm-up/cool-down 47-58 W are below Power Z2. | Read | With FTP 105 W the % look easy but the watts are near his real steady power. Not unsafe; not well aimed either. |
| 20 | wording / rule gap | No rule on when a ride needs structure. | Read | Proposal: easy rides of 30 minutes or less are one step. |
| 21 | true, small | Heights: 45-55% = 31% (35 px), 55-65% = 37.5% (42 px), no target 20% (22 px). Scale is mid % / 160 (`calendar/_figures.py` 178). | Read on the live page | A 7-pixel step looks like no step. |
| 22 | bug | `_step_chart.html` 22: hidden text ". Every step is listed below." The plan card has no step list (`_plan_card.html` 26-29); targets live only in hover tips and screen-reader labels. | Read | Copied from the workout page, where the list exists. |
| 23 | bug in the figure + wording | `_plan_part.py` 57-64, 97, 108: `this_week_above_threshold_rides` counts only the current ISO week (14 Dec). Nothing is sent for week 2. | Read | "Zero so far" does not explain one hard session: the coach gave no reason. |
| 24 | rule gap | methods.md has no VO2 max session description; D2 sports-science-reference has none either (searched). | Read | The coach invented 5 x 1 min, then 4 x 1 min. |
| 25 | by design, JP's call | `calendar/_limits.py` 5-12: step names are Garmin Connect's ("Bike"); target text "Custom Power" is Connect's too. | Read | Chosen in M2 to match Connect. |
| 26 | bug | `web/_plan_card.py` 43-44: "Because of your typical week of the last six weeks." added after every reason. | Read | |
| 27 | true, by design | `calendar.html` 55 includes the whole plan card in the Calendar band. | Read | Visible change, JP's call. |
| 28 | true, by design | `web/_calendar_plan.py` 160-164 sums every planned session, missed ones included. | Read | "0:00 (50:00 planned)" is accurate but unhelpful. |
| 29 | bug + form gaps | `web/_profile.py` 52 cuts an Other activity name to 60 characters without telling (the text is exactly 60). Injuries "none" not ticked with an empty list is allowed (`athletes/_profile_models.py` 99-111). Goal text is as typed. | Read | Profile is test data until re-onboarding (memory). |
| 30 | true, design gap | `day.usual_load` and `load` are TRIMP over all sports; week of 23 Nov: walk 30, ride 18 (profile.load.weeks). | Read | Plan size is based on all-sport load. |

(There is no item 17 in the findings file.)

---

## C. Problems not on the list, most important first

1. **FTP 105 W vs 68-72 W from rides (A3).** Any future threshold or VO2 max session in % of FTP would ask a man in chemotherapy for more than his recent 5-minute best. The coach is told never to lower FTP from rides and is given no check. Highest risk.
2. **The 3-minute refusal message teaches the coach to drop targets (A1).** Every future non-ERG plan with short efforts will do the same.
3. **Week 2 of the plan triples his riding** (3 rides, 67 minutes, one hard) while the text says "at that size or a little above it" against "about one ride of 20 minutes". No check compares plan size with recent riding. (Read: card; inferred: no check, from `_plan_checks.py`.)
4. **A hard session in the second week of a chemotherapy cycle with nothing to go on.** The app holds no cycle days and no record of how JP usually feels in each part of a cycle, and methods.md has no rule for treatment. The coach should not invent medical rules either; it needs JP's own pattern, in structured form.
5. **Refused tries are invisible on "What the coach saw" and doubled the cost (A2).** The event log also calls the plan thread "Coach chat".
6. **CP from rides uses a hidden ride (item 10)**, so W′ and CP the coach reads are from a ride the rest of the app ignores.
7. **Plan rides look back only 14 days.** After two weeks without riding (normal during treatment), the coach plans from a "typical week" that is mostly empty.
8. **Two ERG settings.** Profile says `indoor_setup.erg: false`; `ride_settings.erg` is null (unknown). The check treats null as off, so it works, but the coach sees two answers.
9. **The same plan is described three times** (reply text, card summary + reason, week lines). This, more than "full" detail, is why it reads long.

---

## D. Causes (most items share a few)

1. **Sourcing notes written as things to say (16 Dec coach wording and the slice 2 lines).** methods.md 125, 126, 130-132, 135, 137 tell the coach to say "no published rule" and "this is our way of working". Items 4, 6 (part).
2. **"Let the athlete decide" all through methods.md** (line 5 from the original D2, plus 88, 126, 130-132, 134; several from 16 Dec), reinforced by JP's own profile line "let morning readings and feel guide load". Item 6.
3. **"Cite every figure" with no rule on how to write them.** house.md 27-31, methods.md 55. Items 1, 5, 18.
4. **Plan schema and window.** Letters as workout keys, cycling-only workouts, window capped at next Sunday, hard-ride count only for this week, rides from 14 days. Items 2, 8, 9, 11, 23.
5. **Profile text instead of data.** Treatment only as free text; no FTP sanity check; a 60-character cut. Items 7, 8, 29, C1, C4.
6. **3-minute rule built from v1 (targets only) and silent in house.md.** Items 3, 21 (24 Dec), C2.
7. **Card template bits copied from other pages.** Items 22, 26, 27.
8. **Data consistency.** Hidden rides, all-sport load, test sessions. Items 10, 14, 30.

---

## E. Proposed fixes, in priority order

Each says what it costs per coach call (the instruction text is cached, so a word change costs little), the risk, and who decides. Nothing here is built without JP's yes.

1. **FTP that matches the rides.** (a) Now, no code: JP sets FTP from his own data in Settings > Your numbers (for example 68 W, 95% of his best 20 minutes), or tells the coach to suggest how. (b) Later, code: send the coach a plain flag when the FTP in force is more than 20% above 95% of the best 20 minutes in 90 days, and tell it to propose a new FTP or a test instead of using % targets. Tokens: about +40. Risk: low. **JP decides** (a) and whether a maximal test is right during treatment. Recommendation: (a) now, with a test only when JP feels up to it.
2. **DROPPED 17 Dec at JP's request (do not raise again).** ~~Treatment cycle as data, and the plan covers the whole cycle.~~ Add an optional, private "treatment" part to the profile (start date, days on, days off, number of cycles, and JP's own words on how each part usually feels). The plan part lists each day's place in the cycle. Allow the plan window to run to the end of the current cycle's off week (here 3 Jan), still at most 3 weeks. One instruction line: plan load around the cycle as the athlete describes it; never give medical advice. Tokens: about +150. Risk: medium (schema change, new form field). **JP decides** (visible change and scope). Recommendation: yes.
3. **3-minute rule for every timed step without ERG,** with or without a target, recover steps included; one sentence in house.md; new refusal text: "Without ERG every step must last at least 3 minutes. Use longer efforts, not efforts without a target." Tokens: about +40. Risk: low, but if the calendar check changes, JP's own workout builder refuses short steps too. **JP decides** whether the rule also binds his own workouts and covers recover steps. Recommendation: coach plans always; his own builder too.
4. **Coach voice rewrite (methods.md and the D2 copy).** Turn every "say so / no published rule / our way of working" into a note for the coach only ("this is our own rule; never mention sources or rules to the athlete"). Replace "offer a choice / let them decide" with "decide and give the reason in one sentence; the athlete can reply to change it". Add: never write figure paths or workout keys in text; at most 3 numbers in a chat or plan reply, morning readings said in words and true to the markers. Tokens: likely fewer than now. Risk: medium. It reverses the agreed D2 "autonomy-supportive" line, which had a source, so it is **JP's decision**. Recommendation: yes, and JP may also edit his own profile line "let morning readings and feel guide load".
5. **Voice check in code** (Claude's technical choice): refuse a reply whose text holds a dotted figure path, "published", "you decide", or a bare workout key. Free per call; a refusal costs one retry (~$0.10-0.15).
6. **Plan size check** (Claude's technical choice, threshold needs JP): refuse a plan whose weekly riding minutes are more than 1.5 times the most in any of the last 6 weeks (methods.md 60 already calls 1.5 times "well above"), unless the athlete asked for more. Free per call. **JP confirms** the 1.5.
7. **Plan inputs** (Claude's technical choices): rides from 42 days, not 14; hard-session count for each plan week; riding load separate from walking; workouts keyed by short names; mark sessions JP made as tests if named "test" (or JP deletes them). Tokens: about +100-200 per plan call. Risk: low.
8. **Card fixes.** Claude's: drop "Because of ..." (26); show the step list with watts under each chart (22); stronger height scale so a 10% change shows (21); no-target steps drawn as a hatched bar, not one height. **JP's**: plain step names instead of Garmin's "Bike"/"Custom Power" (25); a compact Calendar band with a link to the full card (27); "planned" totals without missed sessions (28); easy rides of 30 minutes or less as one step (20). Tokens: none. Risk: low.
9. **Data consistency** (Claude's technical choices): CP from rides skips hidden rides; profile form shows the 60-character limit instead of cutting; injuries "none" asked as a yes/no. Risk: low; CP from rides changes for JP.
10. **Strength and VO2 max sessions** need sourced research first (no guidance exists in methods.md or D2). Strength on the card needs a non-ride session type or calendar notes in plans. **JP decides** scope. Recommendation: research note first, build later.
11. **Visibility** (Claude's): "What the coach saw" lists refused tries with their tokens; event log names the plan chat correctly. Free.
12. **Reply length:** plan reply at most about 150 words; the card carries the detail. Tokens: fewer. **JP decides** the length.

Suggested order: 1(a) now; then one build with 3, 4, 5, 26 and 22 (wording plus small code, one PR); then 6; then the rest. (Fix 2 dropped by JP.)

---

## F. What a real-coach test needs

Every M3 slice was declared done on a fake coach that returns a fixed reply. A fake proves the code paths; it cannot show how the real coach reads our wording. Before saying "done" on anything the coach writes:

1. **One real call per wording change, with JP's yes each time** (about $0.15-0.35 per Plan ahead call at today's size). Run it on JP's server or on a copy of his database.
2. **A fixed input:** keep the 17 Dec package (/saw/8) as the test case, on JP's server or in project files only, never in the repo (it holds his health details).
3. **A written pass list, checked against the real reply:** no figure paths or keys in text; no sourcing talk; no "you decide"; at most 3 numbers; every timed step at least 3 minutes without ERG; targets within what his rides show; plan size within the size check; off week planned or named; card text matches the reply.
4. **Check the event log for refused tries**, and count them in the cost.
5. **Run the code checks (E5, E6) over all stored real replies**, which costs nothing and catches old wording problems.
6. Fake-coach tests stay for code paths, but a review may only say "wording checked" after steps 1-4.
