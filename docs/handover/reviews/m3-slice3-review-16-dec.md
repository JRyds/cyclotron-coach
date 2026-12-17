# Review: PR #29, M3 slice 3 (typed plan, plan checks, plan part, reply allowance), v2.2.4

Reviewed 16 Dec 2026 by Claude (Opus), read-only, at commit abaa8c6 on `gemini/m3-slice3`, against
`docs/gemini/task-m3-slice3.md` and `docs/drafts/m3-coach-month.md`.

## Verdict
Sound. Merged. One rule (the Above threshold ride count) must change before slice 5 switches plans on; nothing reads
it yet, so it does no harm today.

## What I ran myself (fresh venv from requirements-dev.txt)
- `ruff check .`: all checks passed. `ruff format --check .`: 313 files already formatted.
- `lint-imports`: 6 kept, 0 broken.
- `pytest -q`: 400 passed (matches Gemini's report).
- GitHub: `checks` and `rules` both success on abaa8c6.
- Not run by me: Gemini's app start-up check (no page changed, so not needed).

## Checked against the task
1. `_plan.py`: Pydantic, `extra="forbid"` on every model; window, weeks (Monday start, 1-300 character reason, basis
   `{"ride": id}` or `{"typical_week": true}`, figures), workouts by key (`calendar.Workout`), add/move/remove changes
   (add needs exactly one of workout key or library id), own_sessions. Stored proposal is exactly
   `{summary, reason, content: {plan, weeks}, base_change_id}`. OK.
2. `_plan_checks.check_plan`: window inside `calendar.window(today)`; at most 2 weeks; a week outside the window is
   refused; ride basis must be a ride in `package.plan.rides` and cite at least one figure that `_checks._figures`
   finds; `typical_week` refused when there was a ride; add/move/remove dates must fall in a listed week; then
   `calendar.preview` adds its problems (workout check, protected sessions, stale or other athlete's ids, 40-change
   limit, change dates inside the window and not before today). Every problem is a plain sentence. OK.
3. `store_plan_card`: stores the new card with `calendar.latest_change_id` written by the app, then supersedes older
   open plan cards using the new `exclude_id` option on `_store.supersede_open`. Tested. OK.
4. `_plan_part.plan_part`: window, sessions 14 days back to window end, notes in window, last 14 days of rides (id,
   date, intent, minutes, TSS/TRIMP, RPE), library names, newest change id, Above threshold count. Kept out of both
   packages (only re-exported from `_package`). OK.
5. Reply allowance: `PLAN_REPLY_TOKENS = 6000` only when the caller passes `allow_plan=True` and the kind is plan,
   chat, note or reply; 3000 otherwise; thinking stays 12000. A cut-off (`max_tokens`) on such a call raises
   "The coach ran out of room. Ask for one week." without a retry and stores nothing. OK.
6. `PLAN_ON` is still `False` (`coach/_checks.py:15`), so no plan card can reach anyone. OK.
7. `house.md`: one bullet replaces the placeholder (+118 words, under the 150 cap). It describes the shape, the
   two-week limit, Monday starts and "Each week has a basis". No source names or study names. `methods.md` and the
   D2 copy are unchanged, so they stay in sync. OK.
8. Sizes: largest new file 245 lines (a test). Import contracts kept. Version 2.2.4 in both places. PR template
   complete; HANDOFF and TRACKER updated.

## Gemini's open point: "Above threshold rides this week"
**Not sound as built.** `bands.above_s` is the count of single seconds of power at or above 105% of FTP (Z5 and up,
`analysis/_process.py:55`, `science/_zones.py:114`), or of heart rate at or above 90% of max HR on rides without
power. One second over 105% of FTP (a start from traffic lights, a short rise) makes `above_s > 0`, so almost every
outdoor ride would count. The coach would then see "two this week" on easy weeks and, by the methods.md rule "do
not suggest another session with Above threshold work when the week already holds two", hold back sessions the
rider has not done. The draft's intent (section 3.4, methods.md Planning) is sessions with Above threshold work,
not brief spikes.

**Rule to use (my technical choice, no new number invented):** a ride counts when the app's own effort finder
(already stored per ride in `bundle["cycling"]["efforts"]`) found at least one effort of kind `vo2max` or
`anaerobic`. Those are efforts of 30-second power at 95% of FTP or more for at least 60 seconds whose average is
above 105% of FTP (`science/_ride_parts.py` `efforts` and `_hard_kind`), which is the same 105% line as the Above
threshold band. Sprints do not count. On a ride without power (or without an FTP), count it when the heart rate
band `above_s` is at least 60 seconds (the same 60-second minimum, `EFFORT_MIN_S`). Say in the code comment that
this is the app's own rule, not a published one. Keep `null` only when no ride this week has either figure.

## Small fixes for later (put in the slice 4 or slice 5 task file)
1. Change the Above threshold count to the rule above, with a test for an easy ride with a few seconds over 105%
   (must not count) and one with 3 x 3 minutes at 110% (must count). Needed before slice 5.
2. `store_plan_card` stores the card and supersedes old ones in two separate database connections. If the second
   step failed, two open plan cards could exist. Low risk; one transaction would be tidier.
3. `house.md` names `plan.rides` and `plan.window`: slice 5 must attach `plan_part` under the key `plan`, or the
   check finds no rides and refuses every ride-based week.
4. PR's "Only JP can judge" item 2 is a technical choice and is settled here; JP need not answer it.
