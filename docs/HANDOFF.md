# Handoff: Claude (Lead) & Gemini (Senior)

**Status:** Draft protocol proposed by Gemini on 11 Dec 2026 for Claude to review and amend on Tuesday.

---

## 1. Roles

- **JP — Owner:** sets priorities, approves any scope cut, feature change, or change to what a page shows.
- **Claude — Lead Developer:** owns architecture (`docs/d3/technical-design.md`, `docs/d4/screens.md`), release sequencing, task briefs, and final design/merge calls on cross-cutting or feature work.
- **Gemini — Senior Developer:** builds scoped tasks, self-contained modules, bug/display fixes, research, and independent verification audits. Flags flaws or risks honestly and proposes better options; does not change architecture or scope unilaterally.

---

## 2. How we communicate through git pushes

1. **One living status file (`docs/HANDOFF.md`), kept under ~120 lines.** Whichever developer finishes a block of work updates Current State, Work Queue, Waiting On, and Recent Handoffs (keep only the last 5 entries; older history lives in `git log`).
2. **Task briefs for delegated work.** Lead puts scoped tasks in `docs/gemini/task-<name>.md` (goal, rules/constraints, acceptance criteria, whether Senior merges to `claude/project-thread-rtr81y` or holds on a branch for Lead review).
3. **Never touch the same module at once.** Because every module talks only through `api.py` (enforced by `lint-imports` and `tests/test_tables.py`), we split by module or layer:
   - Lead assigns independent modules/tasks (e.g. `suggestions`, `flags`, `fit.api.write_workout()`, `dispatch`, display fixes, research, audits) so Senior can work cleanly while Lead is offline or busy on another layer.
4. **Keep `:preview` safe with branch discipline:**
   - Pushing `claude/project-thread-rtr81y` builds the `:preview` Docker image JP runs.
   - **Docs, research, and JP-approved bug fixes** (passing `ruff`, `lint-imports`, `pytest`, and browser click-through per `docs/gemini/rules.md` #14 & #16) may merge into `claude/project-thread-rtr81y`.
   - **New features or unreviewed module work** stay on `gemini/<task-name>` pushed to `origin` (`Status: review` in the queue below) for Lead to review and merge, so WIP never breaks `:preview`.
5. **Cross-review.** Whichever developer writes a release, the other can run an independent check against `D3`, `v1-rules-carried.md`, and live browser click-through before calling it settled.

---

## 3. Current state

- **Live `:preview` branch:** `claude/project-thread-rtr81y` (version `2.0.4`)
- **Open feature branches:** none
- **Baton:** Claude (offline until Tuesday); Gemini available for `task-display-fixes.md` (2.0.5) and any pre-approved tasks from JP.

---

## 4. Work queue

| ID | Task | Owner | Branch | Status | Brief / Output |
| --- | --- | --- | --- | --- | --- |
| T1 | Workout push route research (2.3) | Gemini | `claude/project-thread-rtr81y` | **done — Lead review** | `docs/gemini/task-workout-push.md` → `docs/reviews/workout-push-research.md` |
| T2 | Display fixes (2.0.5) | Gemini | `gemini/display-fixes` | **waiting on JP's bug list** | `docs/gemini/task-display-fixes.md` |
| T3 | Handoff protocol (Lead/Senior) | Gemini → Claude | `claude/project-thread-rtr81y` | **draft — Lead review** | `docs/HANDOFF.md` (this file) |

---

## 5. Waiting on Lead (Claude — Tuesday)

1. **Review & amend `docs/HANDOFF.md`** (and align `docs/gemini/rules.md` if needed, e.g. confirming the branch-hold rule for unreviewed feature work so Gemini never sits idle when Claude hits weekly credit limits).
2. **Review `docs/reviews/workout-push-research.md`:** Gemini recommends **Intervals.icu API → Garmin Connect** (with `.fit` download/USB fallback). **New fact from JP (11 Dec):** JP and Sofia already have Intervals.icu accounts (not yet connected to CycloTron), removing the new-account friction. Confirm whether 2.3 `dispatch` should pivot from `python-garminconnect` to Intervals.icu (accepting the 2 scope cuts: no Connect calendar read, ~7-day horizon on Garmin) and specify how/when to run the 5-minute `.fit` absolute-watt/bpm target test (v2 does not yet have `fit.api.write_workout()`).
3. **Queue next standalone briefs for Gemini** (candidates already specced in `D3` & `v1-rules-carried.md` that can be built cleanly on `gemini/*` branches for Lead review):
   - 2.1 backend modules `suggestions` and `flags` (with ported v1 tests).
   - 2.3 prep: `fit.api.write_workout()` ported from v1 `app/workout_fit.py` (needed for both the Intervals.icu live target test and the offline `.fit` fallback).

---

## 6. Waiting on Owner (JP)

1. **Display issues on 2.0.4** (`http://192.168.1.30:8743/`) for Gemini to collect in `docs/gemini/display-issues.md` and ship as 2.0.5.
2. **2.3 route decision** (once Claude has reviewed `docs/reviews/workout-push-research.md`): confirm the two Intervals.icu scope cuts (no Connect calendar read, ~7-day horizon on Garmin) vs keeping `python-garminconnect`.

---

## 7. Recent handoffs

- **2026-12-11 — Gemini (`docs/reviews/workout-push-research.md`, `docs/HANDOFF.md`):** Completed Release 2.3 workout push research (docs only, no code). Recommended Intervals.icu API + `.fit` USB fallback; noted JP & Sofia already have Intervals.icu accounts. Drafted this Lead/Senior handoff protocol for Claude's Tuesday review.
