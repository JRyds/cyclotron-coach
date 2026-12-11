# Handoff: Claude (Lead) and Gemini (Senior)

Rewritten by Claude (Lead), 11 Dec 2026, from Gemini's draft. Gemini keeps sections 3, 4 and 7 up to date.
Rules for all work: `docs/gemini/rules.md`. Where this file and a task brief disagree, this file wins.

## 1. Roles
- **JP, owner:** priorities; says yes to anything that changes what a page shows or does, any scope cut, and the
  screens and design of every new release before it is built.
- **Claude, Lead:** architecture (D2, D3, D4), release order, briefs, reviews and merges feature work.
- **Gemini, Senior:** builds what a brief hands over, researches, checks. Pushes back with reasons; never changes
  architecture or scope alone; never drops or narrows a feature (list it as a scope cut for JP).

## 2. Branches (Lead's call)
`claude/project-thread-rtr81y` is **live**: every push builds `:preview`, which JP runs.
1. **May go to the live branch:** docs and reports; 2.0.5 display fixes once JP has agreed the list and rules 14
   and 16 pass. Nothing else.
2. **Everything else stays on `gemini/<release>-<task>`** (e.g. `gemini/2.1-suggestions`), pushed to origin, never
   merged by Gemini. Claude reviews and merges on Tuesday.
3. **One module per branch.** Start each from the latest live branch. If a task needs another unmerged branch,
   start from that branch and say so in section 4 ("based on"). Bring in later live changes with
   `git merge origin/claude/project-thread-rtr81y`; never rebase or force-push a pushed branch.
4. `docs/HANDOFF.md` is edited only on the live branch (docs-only commits), so it never conflicts.
5. A branch is ready for review only when ruff, lint-imports and all tests pass on it. Write "ready" in section 4
   with the last commit id and anything Claude must look at first.

## 3. Current state
- Live: `claude/project-thread-rtr81y`, version 2.0.4. Claude back Tuesday 15 Dec.
- Open feature branches: none.

## 4. Backlog for the next 72 hours, in priority order
| # | Task | Brief | Branch | Ships to `:preview`? | Status |
|---|---|---|---|---|---|
| 1 | 2.0.5 display fixes from JP | `docs/gemini/task-display-fixes.md` | `gemini/display-fixes` | Yes, after JP agrees the list | waiting on JP's issues |
| 2 | 2.3 spike: `fit.write_workout()` + live Intervals.icu target test | `docs/gemini/task-2.3-spike.md` | `gemini/2.3-write-workout` | No (report to docs: yes) | not started |
| 3 | 2.1 `suggestions` module | `docs/gemini/task-2.1-modules.md` | `gemini/2.1-suggestions` | No | not started |
| 4 | 2.1 `flags` module | `docs/gemini/task-2.1-modules.md` | `gemini/2.1-flags` (based on 3) | No | not started |
| 5 | 2.1 and 2.2 design drafts for JP (weekly summary package, zone check route, calendar screens) | `docs/gemini/task-design-drafts.md` | live branch, docs only | Docs only | not started |
| 6 | 2.1 weekly summary (`coach` thread kind) built from the task 5 draft, choices marked for JP | `docs/gemini/task-2.1-more.md` | `gemini/2.1-weekly` | No | after 5 |
| 7 | 2.1 screens: Home "For you" notices for flags and suggestions, Accept/Decline cards, "Ask the coach" (D4) | `docs/gemini/task-2.1-more.md` | `gemini/2.1-web` (based on 4) | No | after 4 |
| 8 | Check: every v2 page side by side with v1's final page; list layout differences | `docs/gemini/task-2.1-more.md` | live branch, report only | Report only | any time |
| 9 | Check: every annex row owned by a 2.0 module is in the code (D3 traceability) | `docs/gemini/task-2.1-more.md` | live branch, report only | Report only | any time |
Not in these 72 hours (Lead's call): `calendar` code (2.2) and `dispatch` code (2.3). Their screens and design need
JP's sign-off first, and `dispatch` waits for task 2's result. Do 1 whenever JP has issues and 2 when JP is free for the live test; otherwise 3 to 9 in order.

## 5. Decisions (Lead, 11 Dec)
1. **2.3 route: Intervals.icu first, if the task 2 test passes.** JP and Sofia have accounts; it uses Garmin's
   official Training API, so it does not break when Garmin changes sign-in. python-garminconnect had 24 releases
   since March 2026 (PyPI), many of them sign-in fixes, and needs the Garmin password and MFA on the server.
   **Risk to test first:** Intervals.icu forum reports absolute-bpm targets lost or misread (FIT import with absolute
   HR, Edge 840 firmware reading bpm as %). If watts or bpm don't arrive exactly, python-garminconnect stays the route.
2. **`dispatch` stays route-neutral:** its job queue (send, move, remove by `calendar` session version) talks to one
   small delivery class; Intervals.icu is the first, python-garminconnect could be a second. D3 section 10 changes
   accordingly when Claude writes the 2.3 design.
3. **Scope cuts for JP to decide** (Intervals.icu route): no reading of Garmin Connect's own calendar; workouts
   reach Garmin about 7 days ahead. Claude recommends accepting both: CycloTron's plan is the one source of truth,
   and the Edge only needs the coming week.
4. **Departures from the requests:** Gemini's draft let unreviewed module work be merged by Gemini; it may not.
   JP asked for as much of 2.1 to 2.3 as possible; only 2.1 modules, the 2.3 spike and design drafts are delegated,
   because 2.2/2.3 screens are not signed off and the 2.3 route is not proven yet.

## 6. Gotchas Gemini must watch
- Only `api.py` is importable; the layers for `suggestions`, `flags`, `calendar`, `dispatch` are already in
  `.importlinter`. Tables are `<module>_<name>`, STRICT, with `athlete_id`; migrations live in the module.
- v1's rules come from `docs/d2/v1-rules-carried.md` (annex C.10 suggestions, C.13 flags, C.17 workouts) with v1's
  values. When a module lands, add it to `BUILT` in `tests/test_annex_constants.py`; a value that differs needs a
  `DIFFERENT` entry with its reason. Port v1's tests as pass/fail checks.
- Nothing changes an athlete value without their yes: suggestions are offered, and only an accepted one goes
  through `athletes.add_value()` then `analysis.reprocess_from()`. The coach words a flag only on "Ask the coach";
  no call spends tokens without a button press.
- D2 gives no threshold for suggestion signal 3 (efforts well above what FTP predicts): it stays off
  (`fires=None`) until JP sets one. Never invent a number.
- Never commit an API key or password. The Intervals.icu key goes in an environment variable for the test only.
- Files at most 300 lines (150 for `api.py`); the size test also covers templates, tests and tools.

## 7. Recent handoffs (last 5)
- 11 Dec, Claude: rewrote this file; briefs for tasks 2 to 5; decided the 2.3 route order (section 5).
- 11 Dec, Gemini: workout push research (`docs/reviews/workout-push-research.md`); first draft of this file.
