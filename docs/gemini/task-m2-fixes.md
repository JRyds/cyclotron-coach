# Task: Milestone 2 fixes (three agreed items)

Name for this task: **m2-fixes**. Written by Claude on 16 Dec 2026 from `docs/TRACKER.md` ("Next build"), Claude's
review `docs/reviews/m2-build-review-16-dec.md` (problems 1 and 2) and `docs/reports/m2-planned-sessions.md`
section 5 item 4. **You build, Claude reviews.** Nothing here goes live until Claude has reviewed it, CI and the
PR checklist are green, and JP has said merge.

Build exactly these three items. Do not add, narrow or drop anything. Anything else you think is missing: list it for
JP with a recommendation, do not build it (rules.md items 8 and 10).

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 5 points here) and `docs/TRACKER.md`.
3. `docs/reports/m2-planned-sessions.md`, section 5 (items 1 and 4).
4. `docs/reviews/m2-build-review-16-dec.md`, "Problems" 1 and 2 and "Next build".
5. `docs/drafts/m2-planned-sessions.md`, sections 8 to 14 (decisions 2 and 3: intent copied only without a coach
   note; Unmatch leaves the ride's intent alone).
6. The code named under each item below. Read it before you change it.
7. `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
If anything here conflicts with the code, **stop and report it to JP**; do not work around it.

## Branch
Create **`gemini/m2-fixes` from `origin/claude/project-thread-rtr81y`** (latest, version 2.1.0). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge.
The branch name is a Gemini branch (rules.md item 13); one change per commit, one commit per item at least.

## Item 1: Unmatch must stick
**Problem (review problem 1, proven with a throwaway test):** after Unmatch, the next automatic match matches the same
ride to the session again when the ride's file carries the plan's workout name. Cause: nothing records a hand unmatch.
Sources: `cyclotron/calendar/_matching.py:18-64` (`match`) and `:99-107` (`unmatch`);
callers `cyclotron/web/_calendar_sessions.py:76` (after Schedule) and `:154` (after Move), `cyclotron/sync/_work.py:51`.

**Behaviour wanted:**
1. When an athlete unmatches a session (`calendar.unmatch`, the Unmatch button in the Session pop-up), the app
   remembers that **ride** (activity id) as "unmatched by hand".
2. Automatic matching (`calendar.match`) never picks a remembered ride again, whatever session it would fit.
   Matching **by hand** (`match_by_hand`, the Match button) still works for that ride; when it succeeds, the memory
   for that ride is cleared, so a later Unmatch records it again.
3. Remember the ride, not the session-and-ride pair. Reason, from the code: `move` and version adoption replace a
   session with a new row and a new id (`calendar/_sessions.py:69-97`), so a pair keyed on the session id would be
   lost after a Move. (If you find the pair is safe after reading `_sessions.py`, say so in the report and keep the
   ride-level rule; JP's wish is only that Unmatch sticks.)
4. Unmatch itself stays as it is: it removes the match and leaves the ride's intent untouched (decision 3).
5. The rule applies to every automatic call: Schedule, Move, sync. No page or text changes. Nothing new is shown.

**How (technical choice is yours, say what you chose):** a new table is allowed because `calendar` owns its tables:
add `cyclotron/calendar/migrations/0002_unmatched.sql` with one `STRICT` table named `calendar_unmatched`
(`athlete_id NOT NULL`, `activity_id`, a UTC time; the activity id unique per athlete). Follow how
`0001_calendar.sql` writes tables and the same-athlete trigger. The table test (`tests/test_tables.py`) must stay
green. Keep it inside `calendar`; other modules still go only through `calendar/api.py` (150-line limit).
Whether the memory also needs clearing when a ride is deleted or hidden: **unknown**, check the existing cascade
behaviour for `calendar_matches.activity_id` and say what you found; do not invent a rule.

**Tests to add (`cyclotron/calendar/tests/test_matching.py`, and one web test in `cyclotron/web/tests/test_calendar_plan.py`):**
- match, unmatch, match again returns 0 and the ride stays unmatched (this is the review's throwaway test, kept).
- unmatch, Move the session to another day and back, match again: still not matched.
- unmatch, then `match_by_hand` for that ride works, and a second Unmatch is remembered again.
- another unmatched ride with the same name on the same day still matches normally.
- through the web: Unmatch on the Session pop-up, then Schedule another session: the ride stays unmatched.

## Item 2: Sync matches only new rides, and skips rides with a coach note
**Problem (review problem 2):** `cyclotron/sync/_work.py:51` calls `calendar.match(athlete_id)` after every sync that
stored anything. `match` looks at **every** unmatched named ride on a planned day, not only the new ones, and sync
cannot pass the coach-note set (`sync` and `coach` are sibling layers in `.importlinter`). An older ride with no label
could get the plan's intent and mark its coach note out of date.

**Behaviour wanted:**
1. `calendar.match` takes an optional set of activity ids to look at (name it as you like, for example
   `only: frozenset[int] | None = None`). With it, only those rides are considered. Without it, behaviour is as today
   (web calls on Schedule and Move still look at all rides; item 1's rule applies to both).
2. `sync/_work.py` collects the ids of the rides it stored in that run (the `activity_id` already returned by
   `activities.add_from_fit`, `_work.py:41-42`) and passes only those. Rides already in the app before the sync are
   never matched by sync.
3. Rides that already have a coach note are skipped by the automatic match from sync. A freshly stored ride has no
   note yet, so this is a safety rule. Because `sync` may not import `coach`, do **not** add an import between them.
   Choose one way and say which in the report: (a) `match` itself skips a ride whose id is passed in
   `only` and is already noted, by taking the noted set from its caller as today (`noted=`), which `sync` would have
   to get through an allowed interface; or (b) the web layer / a higher layer passes `noted` and `only`.
   Read `.importlinter` first. **If neither is possible without breaking a contract, stop and report to JP;
   do not relax a contract (rules.md item 12).** Note the review's own statement: "limiting sync's match to the newly
   stored rides removes the rest", so rule 2 alone is the required minimum and rule 3 is the extra safety only if the
   contracts allow it.
4. No change to what any page shows.

**Tests to add (`cyclotron/calendar/tests/test_matching.py` and a sync test in `cyclotron/sync/tests/`; find the
existing sync tests and follow them):**
- two unmatched named rides on a planned day, one old and one new: a sync that stores the new one matches only the new
  one; the old one stays unmatched.
- `match(only=...)` with an id that is not a candidate matches nothing and does not fail.
- a ride with a coach note, if rule 3 is possible: not given the plan's intent.
- a sync that stores nothing does not call match (as today, `if stored:`).

## Item 3: Optional Weight (kg) on /setup
**Problem (report `m2-planned-sessions.md` section 5 item 4, JP 16 Dec):** `cyclotron/web/templates/setup.html:9`
says weight comes from Garmin weigh-ins so it is not asked; `cyclotron/web/_setup.py` does not collect it. An athlete
without a Garmin scale or without a weigh-in in the last 90 days starts with no weight, so W/kg and kJ/kg are blank.

**Behaviour wanted:**
1. `/setup` gets an optional field **Weight (kg)**, placed after Birth date and before FTP, built with the same
   `row(...)` macro and units style as the FTP row (`setup.html:19`, unit `kg`). Help text under the field (suggested,
   adjust if it reads badly): "Optional. Used for W/kg and kJ/kg until Garmin sends a weigh-in."
2. Change the page intro line (`setup.html:9`) so it no longer says weight is not asked: for example
   "Once only. Garmin weigh-ins replace the weight you enter here."
3. On save, a typed weight is stored with `athletes.add_value(me["id"], "weight", kg, "onboarding", today)`
   (kind `weight` is in `VALUE_KINDS`, source `onboarding` is already a valid source, `athletes/_values.py:25-26`).
   Empty means nothing is stored and nothing else changes (the field is optional).
4. A typed value is checked like FTP and max HR: a comma is read as the decimal mark (`athletes.number(..., whole=False)`,
   `athletes/_profile.py:24-33`; weight is not a whole number), and a bad value shows an error on the form and keeps the other typed values. The
   allowed range is **unknown**: no weight limit exists in `athletes/_profile.py` (the weight comment at line 18 says
   "No weight"). Do not invent one. Add a named constant next to `FTP_W` and `MAX_HR_BPM` only after proposing the
   numbers to JP in your first message with a recommendation; until JP answers, build the field with the proposal
   clearly marked in the report. (A sensible proposal would cite a source for the limits.)
5. Garmin weigh-ins supersede it automatically, no extra code: `athletes_values` keeps every weight row and
   `values_on` returns the latest on or before the day, ordered by date then `measured_utc` (`_values.py:85-104`),
   and a weigh-in has a `measured_utc` while the onboarding row has none, so a weigh-in on the same day wins.
   **Confirm this by a test.** Weight is never filled backwards (`_values.py:9-10`, piece A rule 3): the onboarding
   weight applies from the setup day, so rides before it still show "No weight from Garmin". Leave that rule as it is
   and say so in the report; JP decides whether he wants more (list it under "Only JP can judge").
6. Where weight is shown (Home, Activity page, Settings) nothing changes: they read `values_on` and already handle an
   entered weight. Check with a grep that nothing assumes `weigh_in` is the only source of weight, and report what you
   found.

**Tests to add (`cyclotron/web/tests/test_pages.py` or a new `test_setup_weight.py` if that file is near 300 lines):**
- setup with Weight `72,5` stores one `weight` value of 72.5 with source `onboarding`, valid from today.
- setup with the field empty stores no weight and still completes.
- a non-number (for example `abc`) shows an error, keeps the other typed values, completes nothing.
- store a Garmin weigh-in for the same day after setup: `values_on` returns the weigh-in.
- the intro text no longer says "isn't asked here".

## Rules that apply (all of rules.md; the ones that bite here)
- Files at most **300 lines** (150 for `api.py`); the size test covers templates, tests and tools too. If a file nears
  300, split it, as `web/_calendar_*.py` already is. Report any file above 280.
- Modules talk only through `api.py`; `lint-imports` must show 6 contracts kept, 0 broken.
- No invented numbers, labels or names. Unknown means say unknown.
- Checks before handover, from the repo root: `ruff format .`, `ruff check .`, `lint-imports`, `pytest -q`. Run them
  all, put the real outputs in the report.
- **Version bump rule:** this is a fix release. Bump the patch version in both `pyproject.toml` and
  `cyclotron/platform/api.py` from `2.1.0` to `2.1.1`; `tests/test_version.py` fails if they differ. Static files are
  content-hashed, so no other bump is needed.
- Click through on a local copy with its own empty data folder (rules.md item 16), at laptop and phone widths:
  sign up, `/setup` with and without a weight, Calendar: schedule a named workout, Unmatch it in the Session pop-up,
  Schedule another session, and check the ride stays unmatched. No console errors. Never touch JP's real server.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Handover
1. Report to `docs/reports/m2-fixes.md`: files read, each item done or not with where, the choices you made (item 1
   table design, item 2 how `noted` is handled, item 3 weight limits), commits, check results, differences from this
   file, what you could not check.
2. Update `docs/TRACKER.md` on your branch: report and branch rows, and tick queue item 5 in `docs/HANDOFF.md`
   section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full
   `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must
   both appear), numbered "click this, expect that" test steps written from your code, all six checks ticked only if
   true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be
   green. Do not merge anything and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: the weight
   limits (his proposal to confirm), whether rides before the setup day should stay without weight, how Unmatch
   behaves on his real rides, the field wording on `/setup`.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m2-fixes.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
