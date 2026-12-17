# Review: M3 slice 4 (plan card, Accept and Decline), PR #31, v2.2.5

Reviewed by Claude (Opus), 16 Dec 2026, read-only, against `docs/gemini/task-m3-slice4.md` and `docs/drafts/m3-coach-month.md`. Branch `gemini/m3-slice4` at 6a630a3.

## Verdict
Sound. Merged into `claude/project-thread-rtr81y`. Plan cards are still switched off (slice 5), so nothing reaches JP's live app except the screens themselves, which only show when a card exists.

## Run by Claude
- `ruff check .`: all passed. `ruff format --check .`: 317 files already formatted. `lint-imports`: 6 kept, 0 broken. `pytest -q`: 409 passed.
- `tools/pr_check.py` on the PR body: no problems. GitHub checks "checks" and "rules": green.
- Click-through on a throwaway data folder (/tmp/ctdata), local server, Chromium at 1280x800 and 390x844, card seeded with `tools/seed_plan_card.py`:
  - Calendar: "The coach proposed a plan" band above the month, two week lines, Added with three step charts (hover shows step, time and watts, e.g. "Custom Power 50-60% FTP (125-150 W)"), Moved or changed with "your own session" and reason, Removed, Accept and Decline. No sideways scrolling at either width, no console errors.
  - Coach chat thread: same card under the coach's message.
  - Accept from Calendar: "Plan accepted: 3 sessions added.", band gone, sessions in the month; card in Coach chat shows "Accepted", no buttons.
  - Decline: "Declined.", band gone, calendar unchanged.
  - Stale: page open, calendar changed behind it, Accept: "Your calendar changed since the coach wrote this. Ask the coach again.", nothing applied, card "Superseded" with a one-line reason.

## Checked in the code
1. Accept calls `calendar.accept` (one transaction from slice 1); Stale and Refused close the card as superseded and raise a plain `CoachError`, which `/cards/<id>` flashes. Second Accept does nothing (card no longer open).
2. Dated test card: `_checks.action` validates date + workout with `calendar.preview`; Accept schedules a one-add plan. Undated test card unchanged.
3. Section E1: counts a ride with a `vo2max` or `anaerobic` effort, or without power HR `above_s >= 60` s; `None` when no ride has either; the code comment says it is our own rule and cites Stöggl and Sperlich 2015 only for the ~2 hard sessions/week. Matches what JP agreed on 16 Dec.
4. Section E2: `store_plan_card` adds and supersedes inside one `platform.connect()` block; rollback test present.
5. Seed script refuses with no `CYCLOTRON_DATA_DIR`, on `/data`, and on folder names like data/prod/live. It prints what it touches.
6. Layout: card uses the existing panel, button row and M2 step chart partial (v1 `calendar.html`/`workout.html` patterns), no new colours. All changed files under 300 lines (largest test file 257; the report's own line counts are lower than the real ones, harmless).

## Small fixes for later (not blocking; put in slice 5 task file)
1. A stale card that is still open shows no buttons at all (as the task file asked), so the Calendar band stays until a newer card replaces it. Recommend: give a stale card a Decline (or "Dismiss") button so the rider can close it. My task-file wording caused this.
2. Dated test card Accept catches `Refused` but not `Stale`; `Stale` is near-impossible there (base taken at Accept time) but would show an error page. Catch it like the plan path.
3. The report's line counts are out of date (e.g. test_plan_slice4.py 257, not 216).

## Only JP can judge
1. Plan card wording and layout next to v1's pages. Why: how it reads and looks is his call.
2. Where the band sits above the Calendar month on laptop and phone. Why: his screens, his call.
3. The stale-card and "can no longer be applied" messages. Why: whether the wording helps him is his call.
