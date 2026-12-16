# Review: Milestone 3 "the coach writes the month" draft (Claude, Opus, 16 Dec 2026)

Read-only. Nothing edited, committed or pushed in either repository.
Sources: v2 `JRyds/cyclotron-coach` `claude/project-thread-rtr81y` at `f2a3bf9` (v2.2.0, M2 + Progress merged);
v1 `JRyds/cyclotron` `main` at `1237691`. Draft: `docs/drafts/m3-coach-month.md` (128 lines, Gemini, 12 Dec, one edit 16 Dec).

## Verdict

Not sound to build as written. The direction is right and M2 already gives it most of what it needs, but the
draft was written before M2 was built and assumes things that are now wrong or missing. Seven fixes and three
decisions for JP first. Nothing here blocks a docs-only fix PR.

## Files read

v2 docs: `docs/HANDOFF.md`, `docs/TRACKER.md`, `docs/gemini/rules.md`, `docs/reports/drafts-review-15-dec.md`,
`docs/reports/m2-m3-drafts.md`, `docs/gemini/task-m2-m3-drafts.md` (searched), `docs/drafts/m3-coach-month.md`,
`docs/drafts/m2-planned-sessions.md` (all), `docs/d4/screens.md`, `docs/d3/technical-design.md` (sections 1.1, 2, 7.2,
7.3, 10, 11, 12), `docs/d2/sports-science-reference.md` (sections 6, 11, 12), `docs/d2/coaching-methods.md` (planning
part), `docs/d2/v1-rules-carried.md` (searched), `docs/reviews/workout-push-research.md` (sections 1, 2).
Project files: `reviews/m2-planned-sessions-review-16-dec.md`, `reviews/m2-build-review-16-dec.md`.
v2 code: `.importlinter`; `cyclotron/coach/` `_schema.py`, `_chat.py`, `_checks.py`, `_client.py` (model, efforts,
token limits), `_package.py`, `_store.py` (actions), `api.py`, `house.md`, `migrations/0001_coach.sql`;
`cyclotron/calendar/` `api.py`, `_sessions.py`, `_changes.py`, `_view.py`, `migrations/0001_calendar.sql`;
`cyclotron/web/_activity.py` (card route); file sizes of coach, calendar and web files.
v1: `app/plan.py`, `app/workouts.py` (source), `app/migrations/0021_workouts_to_connect.sql`, `app/coach_package.py`
and `coach_notes.py` (searched for plans), `docs/SPEC-V2.md` (planning parts), `docs/DECISIONS.md` (searched).
Not read: v2 `coach/_flow.py` in full, `coach/_view.py`, web card templates, `dataprofile`; v1 `coach_api.py`.

## Findings (severity, source)

1. **High. The coach never learns whether a card was accepted or declined.** The conversation sent to the coach
   holds only who said what (`coach/_package.py:179-182`); the card is stripped from the stored note body
   (`coach/_flow.py:67`) and card status lives only in `coach_actions`. A declined month would be invisible to the
   coach on the next call. The draft assumes the opposite. Fix: send each card's kind, summary and status (open,
   accepted, declined) with its message.
2. **High. A whole month does not fit the coach's reply budget and has no checked shape.** Replies are capped at
   3,000 tokens plus 12,000 for thinking (`coach/_client.py:20-22`); the card's content is a free JSON string
   (`coach/_schema.py:23`), so structured outputs can't check it, and the action's `summary` is at most 200
   characters and `reason` 400. A month with every workout's steps written out will often be cut off (a failed,
   still-paid call) or fail our checks (another paid retry). Fix (technical): the card lists each distinct workout
   once and then dates that point to it; a larger reply budget only for plan calls; a typed plan shape checked by
   `calendar.check_workout` before the card is stored (`calendar/api.py`).
3. **High. Accept has no guard against a changed calendar.** The card is written against the plan at that moment.
   If JP moves or adds a session before pressing Accept, applying it can double-book or undo his change. Draft item 8
   does not cover this; M2 records every change in `calendar_changes` (`calendar/_changes.py`), so it can be checked.
   Fix (technical): store the newest change id with the card; if the calendar changed since, Accept is refused with
   "Your calendar changed since the coach wrote this. Ask again." Also: a revised card (draft item 6) must close the
   earlier open card, which today stays open forever (`coach/_store.py:128-139`).
4. **Medium. The draft names tables and fields M2 did not build.** It says accepting writes `calendar_versions`
   (item 8) and that the package gets "Dated Goals" from `calendar.api` (item 4). M2 built `calendar_changes` with a
   `coach_action_id` column waiting for this milestone (`calendar/migrations/0001_calendar.sql`, `_changes.py:8-41`)
   and goals stay in the coach profile, already in the package (`docs/d3/technical-design.md:61`). What M2 does give:
   `source` on every session (`_view.py:11-14`); moving a session by hand makes it `athlete` (`_sessions.py:69-90`);
   `check_workout`, `workout_figures`, `schedule/move/remove` with `source`. Missing and needed: one
   `calendar.accept(athlete_id, changes, coach_action_id)` that applies a whole card in one transaction (D3 says it
   comes in M3, `technical-design.md:61`). Small catch: editing a coach workout keeps its sessions as `coach`
   (`_sessions.py:146`), so "sessions JP touched" means moved, not edited.
5. **Medium. Post-ride edits reach 7-14 days, but the agreed package sends only this week.** D2 section 12 item 11
   and D3 7.2 send "the current plan and this week's sessions" (`sports-science-reference.md:254`,
   `technical-design.md:407`). Same point as the 15 Dec review, still open. Decision 2 below.
6. **Medium. Database changes the draft does not list.** `coach_threads.kind` and `coach_actions.kind` are fixed lists
   in table checks (`coach/migrations/0001_coach.sql:5,62`); adding `plan` (and a `superseded` status for item 3) means
   rebuilding those two tables in a coach migration 0002. Also `ACTION_KINDS`, `house.md` (which says "one action at a
   time" and lists four kinds) and `_checks.action` change. No new `calendar` table is needed.
7. **Medium. Coaching rules the coach would need are not in its methods text yet.** JP's three choices of 12 Dec (no
   dated goal: Base and Build blocks switched by decoupling under 5%; tests only when signs or JP ask; never cram a
   missed hard session, name repeated misses) are not in `docs/d2` or `coach/methods.md` (searched). The outside
   numbers in draft section 4 and item 14 (Friel 40-50% easier week, Seiler "2 hard sessions a week" and
   "103-110% FTP", CTS 90%/70%, "1-3 / 4-7 days") are still unchecked and must not go in. "4-week Base/Build blocks"
   (item 9) is not in D2 either: D2 has base 8-12 and build 6-8 weeks counted back from a goal
   (`sports-science-reference.md:223`). Decision 3 below.
8. **Medium. Test cards.** D4 says a test card goes "on the plan in 2.2" (`docs/d4/screens.md`, Action cards); today
   accepting one only keeps the card (`coach/_chat.py:73`). The draft does not mention it. Fix (technical, already
   agreed in D4): accepting a test card schedules the test as a coach workout.
9. **Low. v1 never had the coach write workouts.** v1 had a `source` column with `coach` (`0021:25,144`) but no code
   wrote it; v1's spec planned a smaller "Draft next week" button at the suggestions level only (`SPEC-V2.md:226`,
   COA-WEEK-001), never built. So there is no v1 page for the month card; by rule 11 it should reuse v1's calendar
   and workout parts (`_step_chart.html`, session rows) inside v2's existing card, not a new design.
10. **Low. Several (Y) marks have no JP words in the repo.** "Plan month" button, plan thread, 0-3 questions, whole-month
    card, 7-14 days. Gemini's report says JP agreed on 12 Dec (`docs/reports/m2-m3-drafts.md:16`); I can't find his own
    words. D4 has no Plan month button. Treat them as agreed only once JP confirms (decision 1).
11. **Low. Small mismatches.** Intent list leaves out Unstructured (M2 has it); "Easy spin 45 min"-style names are fine
    for matching (M2 matches by day and exact name). Effort `high` for plan calls is a sensible choice.
12. **Note. Garmin push is not in this milestone and doesn't block it.** Milestone 4 is Intervals.icu
    (`HANDOFF.md:18`, `workout-push-research.md` section 2), which sends about 7 days ahead; D3's `dispatch` row still
    says python-garminconnect (`technical-design.md:62`), a doc mismatch to tidy. M3 only has to keep names short and
    steps within M2's limits, which it does. Whether Intervals.icu keeps the workout name is still untested.

## Cost (estimate, not measured)

Prices: Opus 5.5 $4 in, $20 out per million tokens (D3 section 12). Assumptions: about 12,000 tokens in per call (D3's
estimate), up to about 8,000 out with thinking at high effort.
1. Plan month: about $0.20 a call; questions, draft and two tweaks is 4 calls, about $0.80 per athlete per month,
   about $1.60 for both.
2. Post-ride cards: no extra call, but the plan adds roughly 1,000-2,000 tokens to every ride call: about $0.50-1.00 a
   month for both, plus the card's output when one is written.
3. Plan edits in Coach chat: about $0.10-0.20 a message.
Roughly $2-4 a month on top of D3's $10 estimate. Real figures come from `coach_calls` on JP's server.

## Missing tests

Accept applies the whole card or nothing; Accept refused when the calendar changed; Decline changes nothing and the
coach sees "declined" next call; a revised card closes the old one; past, matched and athlete-placed sessions are
untouched unless listed; an invalid coach workout never reaches a card; a cut-off reply is reported, not stored; a
test card schedules the test; the plan in the ride package stops at the agreed end date.

## Build order (small PRs, after JP's yes)

1. Docs: fix the draft (findings 1-8), D2/methods with JP's choices, D3 7.2 and coach tables, D3 `dispatch` row.
2. `calendar.accept()` and a change preview, no AI (calendar only, under 300 lines a file).
3. `coach`: card status in the conversation, coach migration 0002 (`plan` kind, `superseded`), plan in the ride
   package, plan checks in a new `coach/_plan.py`. Fake client in tests.
4. `web`: the plan card (list of changes, week preview from v1's step chart), Accept and Decline, edits in Coach chat.
5. Plan month button and the month flow.
6. Post-ride plan cards (suggestions level) and test cards onto the calendar.
Layering holds throughout: `coach` above `calendar`, `calendar` never imports `coach` (`.importlinter`).

## Could not check

JP's own words for the (Y) items; the outside coaching sources; real token use; whether Intervals.icu keeps names;
anything in a browser (nothing is built).
