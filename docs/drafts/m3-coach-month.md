# Milestone 3: the coach writes and edits the plan, one or two weeks at a time

Rewritten by Claude, 16 Dec 2026, from Gemini's 12 Dec draft and the Opus review
(`docs/reviews/m3-coach-month-review-16-dec.md`). Docs only: nothing built. The file keeps its old name so links hold.
Markers: **(Y, JP 16 Dec)** JP said it; **(T)** a technical choice by Claude, no yes needed; **(Q)** an open
yes/no question for JP (section 11); **unknown** means not checked or not published, and nothing is invented to fill it.

## 1. What changed from the first draft

1. **(Y, JP 16 Dec)** No month. The coach writes **one or two weeks at a time**, and each week is tied to one of the
   rider's own rides and a figure from it. A month of invented sessions is not acceptable.
2. **(Y)** The long-range phase structure (base, build, peak, taper) is only background read from the Planning text
   in `cyclotron/coach/methods.md`. The coach never writes sessions for weeks it has no ride-based reason for.
3. **(Y)** After a ride the coach may see and change the plan up to the **end of next week**.
4. **(Y)** The approved coach wording (about two sessions a week with Above threshold work, strength, events and
   pacing, staying tired, break card) is already in `methods.md` (PR #23, v2.2.1) and is sent on every call. The plan
   rules below point to it and do not copy it. No separate planning file.
5. **(Y)** Where no published rule exists the coach says so and plans short. The outside numbers in the old
   draft (40-50% easier-week cut, 103-110% FTP, 90%/70% consistency, "1-3 / 4-7 days") are removed: none was checked.
6. **(Y)** Goals live only in the coach profile (field `by`, figure goals carry `target_value`). There is no
   `calendar_goals` table. Goals are set in coach conversations. Current goals and data are test data.
7. JP's three choices "from 12 Dec" came only from Gemini's draft, not from JP's words. They are open questions
   (Q2 to Q4), not decisions.

## 2. How a plan starts (nothing runs by itself)

Every path spends tokens only when the rider presses a button or sends a message (D4).
1. **Coach chat (T).** The rider writes "plan next week", "I'm ill", "missed Tuesday". The coach may answer with a
   plan card. Works at any input level, because the rider asked (`house.md`: actions "when they asked for it").
2. **After a ride (Y).** Inside the existing "Get coaching" call, at input level suggestions only, the coach may
   attach one small plan card under the note when the ride warrants it. No extra call.
3. **Plan ahead button on Calendar (Q1).** Opens a new planning chat; the call is made only when the rider presses
   Send. Not built unless JP says yes.

## 3. What a plan covers

1. **Window (T).** From today to the Sunday of next week. Mid-week that is up to 14 days; on a Monday it is 14.
   The coach may choose less (this week only) when its basis is thin. The app refuses any change dated outside it.
2. **Each week has a basis (Y).** The card says, for each week: "because of this ride" (an activity in the package,
   last 14 days) and the figure(s) behind it, cited by dotted path as notes already do, so `_checks._figures`
   verifies them. A week without a ride and a figure is refused. If the rider has no ride in 14 days the coach plans
   from the athlete's typical week of the last 6 weeks and says so (that is the wording already in `methods.md`).
3. **Phases are background (Y).** The coach may say "the table puts you in build at this distance from the event",
   but writes only sessions inside the window. No weeks beyond it, no "week 3 and 4".
4. **Hard sessions (T).** The coach is sent this week's count of rides with Above threshold work (a Later item in
   `docs/TRACKER.md`), so it can follow the existing rule "about two a week, a guide". **unknown:** which stored
   figure marks a ride as having Above threshold work; slice 3 finds it in `analysis`/`trends` and reports it.
5. **Strength, events, staying tired (Y).** As in `methods.md`: the coach asks, says no published rule exists, and
   never gives sets, loads or event power targets. Nothing is added here.
6. **Missing rules (Y).** Not published, so the coach says so each time: how to shorten phases for a close event,
   the size of an easier week, the shape of a week, spacing between hard days (`reviews/plan-sources-16-dec.md`).

## 4. The plan card

A card under the coach's message with Accept and Decline (D4). Nothing changes until Accept. Every card and answer
is kept (`coach_actions`).
1. **Content (T).** A typed plan the app checks (`coach/_plan.py`, Pydantic, `extra=forbid`), sent as the existing
   JSON string in `content`:
   - `window` (from, to) and `weeks`: for each week its start, a one-sentence reason, the ride it rests on, figure paths.
   - `workouts`: each distinct workout **written once**, with a short key (`A`, `B`). Steps use M2's shape.
   - `changes`: one line each: `add` (date + workout key or an existing library workout id), `move` (session id +
     new date), `remove` (session id + reason). Days point to workout keys; steps are never repeated.
2. **What the rider sees (T).** Before accepting: "Added", "Moved or changed", "Removed" lists, with each new
   workout's steps drawn by v1's step chart (as M2 already does) in watts and bpm for today's FTP and max HR.
3. **The app adds, not the coach (T).** On save the app stores the newest `calendar_changes` id as `base_change_id`.
4. **Workout rules (Y).** Short dateless names (1-80 characters), intent from M2's list (Easy, Steady, Hard, the six
   tests, Unstructured), targets as % of FTP or max HR, every workout passes `calendar.check_workout` before a card
   is stored. An invalid workout never reaches a card: the coach is told what was wrong and writes again (the
   existing one retry).
5. **Test cards (T, D4).** A test card may now carry a `date` and a `workout`. Accepting puts the test on the
   calendar as a coach workout. Without them it behaves as today (the card is kept, the rider copies it by hand).
6. **Revising (Y).** The rider can reply "move Thursday to Wednesday". The coach returns a new card; the app closes
   the old open plan card as `superseded` so only one plan card is open.
7. **Reply size (T).** A reply is capped at 3,000 tokens plus 12,000 for thinking (`coach/_client.py`). Because each
   workout is written once, a two-week card is about 1,000 to 2,000 tokens. Calls that may carry a plan card
   (`plan` calls, and notes and replies at input level suggestions) get a reply allowance of 6,000, same thinking
   allowance. It costs nothing unless used. If a reply is still cut off the call fails as today, nothing is saved,
   and the message says "ask for one week".

## 5. Accept: one step, or nothing

1. **One function (T).** `calendar.accept(athlete_id, plan, today, coach_action_id, base_change_id)` applies a whole
   card in one transaction using the existing `schedule`, `move`, `remove` and `save_workout` paths and the existing
   `calendar_changes` log (`source = coach`, `via = coach_card`, `coach_action_id` set; the column is already there).
   Any failure rolls back all of it. `calendar` takes plain data and never imports `coach`.
2. **Stale card (T).** If the calendar has any change newer than `base_change_id`, Accept refuses with a plain
   message: "Your calendar changed since the coach wrote this. Ask the coach again." The card closes as
   `superseded`. This also stops a second Accept after a crash: the first apply already moved the change id.
3. **Protected sessions (Y, kept from the old draft).** Past sessions and matched sessions are never touched. A coach
   card may move or remove a session the rider placed (`source = athlete`) only when it lists it, with a reason, in
   its own "Your own sessions" list. Moving one keeps its source as `athlete` (the rider accepted it; it stays theirs).
   A card replaces nothing else: only what it lists changes.
4. **Names (T).** The M2 calendar has `source` (athlete or coach), `calendar_sessions.replaces_id` and
   `calendar_changes`. There is no `calendar_versions`, `calendar_goals` or `placed_by`; this draft uses none.

## 6. What the coach is told

1. **Card status (T).** Each coach message in the conversation carries its card: kind, summary and status (open,
   accepted, declined, superseded). Today the card is stripped from the stored body and the coach never learns what
   the rider decided (`_package.conversation`, `_flow._save_note`). Fix in slice 2.
2. **House rules (T).** `house.md` (lines 39-42) gains the plan kind, says accepted/declined cards are visible, that
   a declined card is not offered again unchanged, and that "one action at a time" allows one open plan card.
3. **Plan section in the package (T).** `plan`: sessions from 14 days back to the window end (date, name, intent,
   planned minutes, source, matched ride id or missed), calendar notes in the window, last 14 days of rides (id,
   date, intent, minutes, load, RPE), this week's Above-threshold count, library workout names (so the coach reuses
   instead of duplicating), the newest change id. Sent at input level suggestions and in plan chats only, so riders
   at the other levels pay nothing. The package part is in `coach/_package.py`/`_parts.py`; calendar data comes
   through `calendar.api` (`coach` is above `calendar`; `.importlinter` allows it).

## 7. Database changes

1. `coach_threads.kind` and `coach_actions.kind` are fixed lists in table checks (`0001_coach.sql` lines 5 and 62).
   Coach migration `0002` rebuilds both tables with `plan` added, and adds `superseded` to the action status.
   **unknown:** whether the migration runner allows `PRAGMA foreign_keys = OFF` for a rebuild; slice 2 checks and reports.
2. No new `calendar` table. No new table anywhere; `coach_calls` already records tokens per call kind.
3. `EFFORTS` gets `plan: high` (D3 7.3 table updated in slice 2's docs).

## 8. Cost (estimates, not measured)

Prices from D3 section 12: Opus 5.5 $4 in and $20 out per million tokens; cache reads about a twentieth.
1. **Plan call.** About 13,000 tokens in (system text about 5,800 including the approved wording, athlete and
   package, plan part about 1,000 to 1,500) and up to about 8,000 out including thinking: **about $0.20**. Cached
   input makes follow-up tweaks cheaper.
2. **Ride note.** At suggestions level the plan part adds about 1,000 to 1,500 input tokens (about $0.005 uncached);
   when a plan card is written, about 800 to 1,500 output tokens more (about $0.02 to $0.03).
3. **Month for two riders.** A plan chat (3 calls) per rider per fortnight plus cards on a few rides: about $2 to $3 a
   month. Real figures come from `coach_calls` on JP's server after the first week.

## 9. Build in small PRs for Gemini (in order)

Each slice: own tests, files at most 300 lines (150 for `api.py`), `ruff`, `lint-imports` 6 kept, `pytest`, a report
in `docs/reports/`, a `docs/TRACKER.md` update. Only `api.py` is imported across modules; `coach` and `sync` never
import each other; `calendar` never imports `coach`. Claude reviews each on Opus before merge. JP's yes before each starts.
1. **`calendar.accept` and preview, no AI.** `calendar/_accept.py`, `api.py` exports `accept`, `preview`,
   `latest_change_id`. Tests: whole card or nothing; stale refused and closed; past, matched and athlete-placed
   sessions untouched unless listed; outside the window refused; change rows carry `coach_card` and the action id; a
   test card with a date schedules the test.
2. **Coach tables and the conversation.** Migration `0002`, `_store` (supersede), card status in
   `_package.conversation`, `house.md`, `ACTION_KINDS`, D3 7.3 effort row. Tests: migration keeps old rows; the
   coach sees "declined"; a revised card closes the old one.
3. **Plan section and checks.** `coach/_plan.py` (typed plan, window, basis ride and figures, workouts once, calls
   `calendar.check_workout`), plan part of the package, reply allowance for plan-capable calls, Above-threshold count.
   Fake client in tests. Tests: invalid workout never stored; cut-off reply reported, not stored; window enforced;
   week without a ride and figure refused; token allowance only for plan-capable calls.
4. **Plan card in `web` and Accept/Decline.** Lists, week preview using M2's chart partials, Accept calls
   `coach.decide`, which calls `calendar.accept`; stale message; test card onto the calendar. Layout from v1's
   calendar and workout pages (rule 7), compared side by side. No new page. Tests with seeded cards.
5. **Switch it on.** Plan cards from Coach chat and after rides at suggestions level; the `plan` call kind.
6. **Plan ahead button (only if JP says yes to Q1).** One button on the Calendar page; opens a planning chat.

## 10. What this draft was checked against

Read in full or in the parts named: `docs/HANDOFF.md`, `docs/TRACKER.md`, `docs/gemini/rules.md`, the old
`docs/drafts/m3-coach-month.md`; D2 coaching text (`docs/d2/coaching-methods.md` equals `coach/methods.md` Planning);
D3 (sections 1.1, 7.2, 7.3, 12), D4 (action cards); code: `calendar/api.py`, `_changes.py`, `_sessions.py`,
`0001_calendar.sql`; `coach/_chat.py`, `_flow.py`, `_package.py`, `_schema.py`, `_client.py`, `_checks.py`,
`_store.py`, `house.md`, `methods.md`, `0001_coach.sql`; `.importlinter`; project reviews and research listed in the
PR. **Not checked:** real token use; which figure marks an Above-threshold ride; the migration runner's foreign-key
handling; Intervals.icu name handling (Milestone 4); anything in a browser (nothing is built).

## 11. Questions for JP (yes or no; what yes does)

1. **Q1. Add a Plan ahead button on the Calendar?** Yes: slice 6 adds one button that opens a planning chat; tokens
   are spent only when you press Send. No: you ask for a plan by typing in Coach chat. I recommend yes: it is the
   easy place to find; the flaw is one more button on a page copied from v1.
2. **Q2. With no dated goal, may the coach alternate base and build?** Yes: one line in the Planning text: with no
   dated goal, after a stretch of build go back to base, and move to build when decoupling stays under 5% (the 5% rule
   is already in `methods.md`); the coach says no published rule gives block lengths. Costs about 40 tokens a call.
   No: the coach plans only from the last weeks' rides and asks you each time.
3. **Q3. Tests only when signs say so?** Yes: one sentence says the coach never puts a test on a timer, only when
   the FTP signs or you ask (already how the FTP section works). About 25 tokens. No: the coach may suggest a test
   at fixed gaps; nothing published sets the gap.
4. **Q4. Never cram a missed hard session?** Yes: one sentence says a missed Above-threshold session is dropped, not
   squeezed next to another, and a pattern of misses is named and asked about. About 40 tokens. No: the coach decides
   case by case. These are our way of working; no published rule, and the coach says so.
