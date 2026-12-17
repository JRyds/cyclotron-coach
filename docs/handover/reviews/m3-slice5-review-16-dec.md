# Review: M3 slice 5, plan cards switched on (PR #33, gemini/m3-slice5, v2.3.0)

Reviewed by Claude (Opus), 16 Dec 2026, read-only. Head commit 35f7d12. Base claude/project-thread-rtr81y.
Checked against docs/gemini/task-m3-slice5.md and docs/drafts/m3-coach-month.md.

## Verdict (re-review 16 Dec, head f8fe7c4): sound. Squash-merged into claude/project-thread-rtr81y as 7e8abe8.

Re-review: Gemini's fix builds the ride-note plan part from today and checks the plan against the window sent
(`package["plan"]["window"]["from"]`); D3 cost line now says the numbers are fake-client placeholders; new test
(ride Monday, coached Tuesday, Accept works). Claude ran ruff format/check (clean), lint-imports (6 kept, 0 broken),
pytest (419 passed), and a browser click-through on a throwaway data folder with the fake coach at 1280x800 and
390x844: Coach chat plan card shows Accept and Decline; Save and get coaching on an older ride (5 Jan 2026, coached
16 Dec) gives a note with a plan card that has Accept and no notice; it supersedes the chat card; Calendar band shows
it; Accept adds the session and the band goes away; /coach and /settings open; no page errors. CI checks and rules
green.

## First pass verdict: not sound yet. One fix needed before merge.

### Must fix: plan cards from a ride note are dead on arrival when the ride is not from today

In `cyclotron/coach/_flow.py` `_context`, the plan part is built with the ride's date
(`_package.plan_part(athlete_id, day)` where `day = item["local_date"]`), and the plan check in
`_checks.action` also runs with the ride's date as "today". The Calendar, the card view and Accept all use the real
today (`_package.today`). So when the rider presses Get coaching on any ride from an earlier day:

1. the coach is told the plan window starts on the ride's date (in the past);
2. a plan that follows that window passes the app's checks and is stored as the open card;
3. the card immediately shows "This plan can no longer be applied: Plan window cannot start before <today>. Ask the
   coach again." with no Accept, and Accept fails with the same message.

Reproduced with the fake client (ride on Mon 5 Jan, Get coaching on Tue 6 Jan):
`window sent to coach: {'from': '2026-01-05', 'to': '2026-01-18'}` then card notice
`Plan window cannot start before 2026-01-06`, Accept refused. The money for that call is spent and the card is
useless. The same applies to replies on an older ride's note. The slice 5 ride-note test does not fix "today", so it
does not see this.

Fix (small): in `_flow._context`, build the plan part with `_package.today(athlete_id)`, not the ride's date; and in
`_checks.action` (plan branch) run `check_plan` against that same today (for example the `from` date of
`package["plan"]["window"]`, which is today). The note's own figures and checks keep the ride's date. Add a test:
ride yesterday, Get coaching today, the plan card is stored with a window from today and Accept puts the sessions on
the Calendar.

## What I checked and found right

- `PLAN_ON = True`; `_checks.action` runs `check_plan` with the real package and known figures on every plan card
  before it is stored, and refuses a plan card when no `plan` part was sent (so onboarding or lower levels cannot
  store one). Note, reply and check stages all pass package and known through.
- Plan part sits under the key `"plan"` in Coach chat (suggestions level, or any `plan` thread) and in ride
  check/note/reply calls at suggestions level only. Tests read `package["plan"]["rides"]`.
- `"check"` added to `PLAN_CAPABLE_KINDS`; the 6000-token allowance is used only when the caller allows plans
  (`allow_plan and plan_capable`), and the cut-off message only then.
- Lower input levels: ride note package and general chat package are byte-identical to before, 3000-token
  allowance (tests compare the sent text). No extra tokens there.
- `save_action` sends plan cards through `store_plan_card` (base_change_id, older open card superseded: one open
  card at a time). Other cards stored as before.
- Call kind `plan` (effort high) in plan threads, `chat` (effort medium) in general threads; `coach_calls` records
  the kind.
- E1: a stale open card now shows the notice, no Accept, and Decline. Web test covers Decline closing it without
  touching the Calendar.
- E2: dated test card Accept catches `calendar.Stale`, marks it superseded, plain message. Test covers it.
- Version 2.3.0 in both places; files under 300 lines (largest code/test file 255); D3 section 12 line present.
- PR template complete; CI `checks` and `rules` both green on 35f7d12.

## What I ran myself vs took from Gemini

- Ran myself: `ruff format --check .` (321 files formatted), `ruff check .` (clean), `lint-imports` (6 kept,
  0 broken), `pytest -q` (418 passed), and the reproduction above with the fake client.
- Took from Gemini's report: the browser click-through at laptop and phone width. I did not repeat it, because the
  fix above changes the flow and the click-through should be done after it.

## Small fixes for later (do not block)

1. The D3 section 12 line quotes the fake client's fixed numbers (10 in, 5 out, 100 cache write). They are test
   constants, not an estimate. Replace with the draft's section 8 estimate (about 1,000-1,500 extra input tokens per
   ride note at suggestions; about $0.20 a plan call) and keep "real figures come from coach_calls".
2. `_checks.action` imports `_plan_checks` inside the function; move it to the top if no import loop, or add a one-line
   comment why.

## For JP once merged (after the fix)

- At suggestions level every Get coaching, reply and Coach chat message now carries the plan part (about 1,000-1,500
  extra input tokens each, per the draft). Check `coach_calls` cost after a week.
- The first real plan the coach writes for your own week: is it tied to a real ride and figure, and are the sessions
  sensible.
