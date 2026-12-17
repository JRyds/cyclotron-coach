# Task: plan workout wording — tell the coach what a workout looks like (v2.3.2)

Name for this task: **plan-workout-wording**. Written by Claude on 17 Dec 2026. **You build, Claude reviews.** Nothing goes
live until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**JP said yes to this fix on 17 Dec.** It is a bug fix for something JP reported, so rules.md item 9 applies (go ahead,
say what you did). It changes what the coach is told, not what any page shows.

## Why (the bug, in plain words)
On 17 Dec JP's first real Plan ahead call failed twice with
`workouts.A.items.0: Unable to extract tag using discriminator 'item'` and cost 14 cents. The plan section of
`cyclotron/coach/house.md` (the `plan` bullet under "Actions", around line 41) says only
`"workouts": {"A": <workout>, ...}` and never defines `<workout>`. The real check
(`cyclotron/calendar/_check_steps.py`, `Workout`) needs every entry in `items` to carry `"item": "step"` or
`"item": "repeat"`. The coach invented its own format, so the card was refused both times. Our tests used a fake coach
that was handed good workouts, so the gap stayed hidden.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` and `docs/TRACKER.md`.
3. `cyclotron/coach/house.md`, `cyclotron/coach/methods.md`, `docs/d2/coaching-methods.md`.
4. `cyclotron/calendar/_check_steps.py`, `_check_targets.py`, `_limits.py`, and `cyclotron/coach/_plan.py`
   (`CoachPlan`, `AddChange.workout`, `to_calendar_plan`).
5. `cyclotron/coach/_plan_checks.py` (`_validation_messages`, `check_plan`) and `cyclotron/coach/_flow.py`
   (the retry text built from the problems, and the final `CoachError`).
6. `cyclotron/coach/tests/test_methods_text.py` (word baselines) and the plan tests in `cyclotron/coach/tests/`.
7. `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py`.
Send me the list of files you read. If anything here conflicts with the code, **stop and report it to JP**.

## Branch
Create **`gemini/plan-workout-wording` from `origin/claude/project-thread-rtr81y`** (latest, version 2.3.1). Never push
code to a `claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One
change per commit.

## What to build

### A. Define `<workout>` in `house.md`
In the `plan` bullet of `cyclotron/coach/house.md`, add a short definition of `<workout>` and one worked example.
Say in plain words:
- A workout is `{"name", "intent" (optional), "notes" (optional), "items": [...]}`; `items` has at least one entry.
- Every entry in `items` is either a **step** or a **repeat**, and says which with an `"item"` field.
- Step: `{"item": "step", "type", "duration_kind", "duration_s", "target": {"kind": "power_pct_ftp", "low_pct", "high_pct"}}`.
- Repeat: `{"item": "repeat", "count", "steps": [<step>, ...]}`; one level only (a repeat holds steps, not repeats).

**Every allowed value comes from the real model. Do not invent any.** Read each one from `_check_steps.py`,
`_check_targets.py` and `_limits.py` and say in your report which line each came from. At least: the allowed `type`
values, the allowed `duration_kind` values and which duration field each takes, the `count` range, the percentage
range for `power_pct_ftp` (low not above high), the length limits on `name` and `notes`, the rule that `intent` must
be a known label (`activities.LABELS`) or be left out, that `extra` fields are refused, and that a rest step has no
target. Keep to what the coach needs to write a valid cycling workout from power targets; do not list the target
kinds the plan does not need (cadence, speed, HR) unless a check requires them. The words "FTP percent" are the
athlete's FTP; the coach never writes watts.

The worked example is one short interval workout (warm-up, one repeat of work and recover steps, cool-down). It must be
real JSON inside the file and must be the example your test (D3 below) extracts and validates.

Keep it short. Report the word count added to `house.md` and the token delta per call (see "Report").

### B. Mirror it in `docs/d2/coaching-methods.md`
Per the existing pattern (the D2 file mirrors `methods.md`), add the matching wording to
`docs/d2/coaching-methods.md` **only if** the plan section of `house.md` is mirrored there today. If `house.md` text
is not mirrored in D2 (check: `grep` for the `plan` action text), do not add it and say so in the report. Keep the
methods word-baseline test (`test_methods_text.py`) consistent: update the house.md constants (`SLICE2_HOUSE_WORDS`, `MAX_SLICE3_HOUSE_WORDS`) and the
comment block with the new real counts, and keep the cap meaningful (add a named constant for this slice's words
rather than loosening the old one).

### C. A plain message when the plan has the wrong shape
When a plan fails the shape check (`CoachPlan.model_validate` or `to_calendar_plan` raising `ValidationError`), the
retry text sent to the coach and the final `CoachError` shown to the rider currently show only the validator's raw
words. Change `_validation_messages` in `cyclotron/coach/_plan_checks.py` so that an error caused by a missing or
unknown `item` tag in a workout (find the exact Pydantic error type by reproducing the 17 Dec error; it is a
`union_tag_not_found` or `union_tag_invalid` error at `workouts.<key>.items.<n>`) gets a plain sentence that names
the place and says what to do, for example: `workouts.A.items.0: every workout item needs "item": "step" or
"item": "repeat". A step also needs type, duration_kind, a duration and a target; a repeat needs count and steps.`
Other errors keep their current text. The sentence must fit the 300-character cut in `_flow.py`'s final message
(shorten it if needed; the retry text is not cut). `plan_checks.py` and `_flow.py` must stay at 300 lines or less.

### D. Tests (fake client only; no real coach call, no key)
1. **Example parses and validates:** extract the worked example from `house.md` (find the fenced JSON block; fail the
   test if there is none), `json.loads` it, then check it with the real check
   (`calendar.check_workout` through `cyclotron.calendar.api` if exposed there, else through whatever `coach` already
   uses; `coach` may import only `calendar.api`). The result must have no problems for an athlete with ERG on and
   off (the 3-minute rule for power-target steps without ERG: make the example's work steps at least 3 minutes so
   it passes both).
2. **Example works in a whole plan:** put the example in a `plan` reply from the fake client in
   the same style as the existing slice 3 and 5 plan tests (valid window, week basis, one add change pointing at the
   example's key) and show a card is stored (no `CoachError`).
3. **The 17 Dec shape is refused with the plain message:** a fake coach reply whose workout items lack the `item`
   field must be refused (no card stored), the retry text sent to the coach must contain the plain sentence from C,
   and the final `CoachError` after two refusals must contain it too (within the 300-character cut).
4. **Other errors unchanged:** one existing non-tag error keeps its old text.
5. `tests/test_methods_text.py` word-count test updated and passing.

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the
  real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. `house.md` and the
  tests must stay inside it; report any file above 280.
- **Version:** bump from `2.3.1` to **`2.3.2`** in both `pyproject.toml` and `cyclotron/platform/api.py`;
  `tests/test_version.py` fails if they differ.
- No page changes, so no click-through is needed. Say so in the PR.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Not done until a real call works (read this)
Passing tests do **not** finish this fix. The bug hid because tests used a fake coach. The fix is done only when
**one real Plan ahead call on JP's server produces a plan card**. That check is made by **Claude together with JP**
after the build is merged and the new image is running. **You may not claim it in the report or the PR.** Write
under "What I could not check": "A real plan call on JP's server (Claude and JP check this)." If the real coach
still invents a format, the wording is not enough and that is the next task; do not widen this one.

## Report
`docs/reports/plan-workout-wording.md`: files read, each allowed value in the new wording with the file and line it
came from, what was built with files and lines, tests added, commits, the real check outputs, differences from this
file, what you could not check. **Record the token delta added per coach call:** words added to `house.md` times your
usual words-to-tokens ratio (use the one in `docs/reports/coach-wording.md`), stated as "about N tokens per call"
and what share of a call that is.

## Handover
1. Update `docs/TRACKER.md` on your branch (job file row, report row, branch row); add queue item 14 to
   `docs/HANDOFF.md` section 5 and a line to section 7.
2. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full
   `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md
   must both appear), numbered "click this, expect that" steps written from your code (for tests: run this command,
   expect these results; no page changed), all six checks ticked only if true, and 1 to 4 "Only JP can judge" items
   each with "Why only JP". Likely: (1) a real Plan ahead call yields a card, why only JP: his real coach and key.
   Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
3. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why, ending with Next:.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-plan-workout-wording.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
