# Review: plan-fixes (v2.4.0), PR #38, 17 Dec 2026

Reviewer: Claude (Opus). Branch `gemini/plan-fixes` (head 05de6d1), task file `docs/gemini/task-plan-fixes.md`.

## Verdict: sound, merge
All parts A to H are built as the task file says. Nothing narrowed or invented that I found.

## What I ran myself
- ruff format/check clean, lint-imports 6 kept / 0 broken, pytest 450 passed.
- Migration 0003 on an old-format database (made with v2.3.2 code, a seeded plan card and two coach calls): every table keeps its rows, the two calls get `package_id` null and `refused` 0, integrity and foreign-key checks clean.
- Click-through on a throwaway copy with a seeded plan card, no real coach, laptop 1280 and phone 390: Calendar band, Coach chat card, workout page, profile form, Your numbers. All 200, no console errors. Band shows summary, reason, Accept, Decline, "See the plan" (goes to the right Coach thread). Accept from the band adds the sessions and removes the band. Card week lines have no "Because of"; every step is listed with watts under each chart; bars step by zone (tempo, VO2 clearly taller; 45-55% sits one level under 55-65%).

## Points checked hard
a) 3-minute rule: now refuses every timed step under 180 s without ERG, any type, inside repeats, with or without a target; message as agreed. Gap left (task file asked only for timed steps): a step measured by distance, calories or a power/HR condition has no minimum, so the coach could still write e.g. a 400 m effort. Proposed fix below.
b) Voice: methods.md now tells the coach to decide, give one reason, no sourcing talk, about 150 words, at most three numbers. Code refuses figure paths, workout keys, "you decide", "up to you", "your call", "published", "our/my way of working", and plan replies over 200 words. The three-number limit is text only (not code-checked, as agreed). Whether a real coach keeps it short can only be seen in a real call.
c) Size and hard-session checks: cap = max(60, 1.5 x biggest of last 7 weeks); counts ridden + planned-from-today, missed and already-ridden sessions left out, removed/moved sessions handled. Hard = intent "hard" or any step above 105% FTP, plus rides already counted. No loop: still one retry (2 tries max per request), then a plain error. Risk: if JP's own planned sessions already exceed the cap, the coach must remove some or both tries are refused (two paid calls, no card).
d) Migration: fine (above).
e) Display: fine. Small looks: "See the plan" is taller than Accept/Decline; on phone the watts wrap "(48-/56 W)".
f) Tokens: system text +172 words (~240 tokens, cached). Not in Gemini's report: the plan package now carries 6 weeks of rides and sessions instead of 2, roughly +500 to +1,000 tokens per plan call at JP's riding (my estimate, under $0.01 a call).

## Later fixes (proposals for JP, not built)
1. Close the distance/calories loophole: without ERG, coach plan workouts may use only timed or lap-button steps.
2. When both tries are refused, nothing is saved, so the refused calls show only in the event log, not on What the coach saw.
3. Make "See the plan" the same height as Accept/Decline.

## Still outstanding
One real Plan ahead call on JP's server (his yes, about $0.30), checked against the task file's "Not done until a real call passes" list.
