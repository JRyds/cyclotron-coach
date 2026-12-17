# Review: M3 slice 6, Plan ahead button (PR #34, gemini/m3-slice6, v2.3.1), 16 Dec 2026

Reviewer: Claude (Opus), read-only. Head 5d17af3. Checked against docs/gemini/task-m3-slice6.md and
docs/drafts/m3-coach-month.md (Q1 yes).

## Verdict
Sound. Built as the task file says, nothing missing, nothing extra of note. Merged.

## Run by Claude
- `ruff format --check .`: 323 files already formatted. `ruff check .`: all passed. `lint-imports`: 6 kept, 0 broken.
  `pytest -q`: 425 passed.
- GitHub checks "checks" and "rules": green. PR template complete (handover files incl. HANDOFF and TRACKER,
  test steps, six checks, three "Only JP can judge" items with why).
- Click-through on a throwaway data folder (/tmp/ct6), local server, fake coach client, Chromium at 1280x800 and
  390x844, input level set to `questions`:
  - Calendar month and week: one "Plan ahead" button, next to Workouts in the top bar (laptop: right of the month
    name; phone: wraps to its own line with Workouts). No sideways scrolling.
  - Press Plan ahead: lands on /coach?thread=N, heading "Plan ahead", empty "Message" box, the agreed help line
    under it. Fake coach calls: 0.
  - Type and Send: one coach call, plan card shown under the reply.
  - /coach list: "Plan ahead: <first words>". No console errors at either width.

## Checked in the code
1. `POST /calendar/plan-ahead` (web/_calendar.py): `need_user`, CSRF through the router's `verify_csrf` like the
   other calendar posts, calls `coach.new_plan_thread`, redirects. No call, no message written.
2. `coach.new_plan_thread` is a thin wrapper over `_store.new_thread(..., "plan")`; web never touches coach tables.
3. Ownership: `thread_row` filters by athlete, so another athlete's thread id opens nothing on GET, and on Send
   falls back to a new general thread of their own (unchanged behaviour). Test 1 covers it.
4. Plan threads use call kind `plan` and get the plan part at every input level (slice 5 code in `_chat.chat`,
   unchanged); test 3 shows the general chat at `questions` gets no plan part.
5. General chat and onboarding unchanged (only the heading/label switch on `thread.kind == 'plan'`).
6. Paused or no key: page opens, Send shows the existing message, no call (test 6).
7. Sizes: test_plan_slice6.py 283 lines (over the 280 report line, under the 300 cap; reported). coach/api.py 45.
8. Layout: v1 (JRyds/cyclotron main, app/templates/calendar.html) has no plan button; the button sits in the same
   `.cal-bar` as v1's Today / arrows / month / Week-Month, beside v2's Workouts, same button style.

## Small things for later (none block)
1. Each press of Plan ahead makes a thread even if nothing is sent, so unused ones show in the Conversations list as
   "Plan ahead · 0 messages". Option: hide threads with no messages from the list.
2. The box label reads "Message" (not "Reply") on an empty plan thread. Not in the task file but harmless and sensible.
3. test_plan_slice6.py is 283 lines, close to the 300 cap; split if it grows.

## Only JP can judge
As in the PR: button position on his screens, the name and help line wording, a real planning chat on his rides.
