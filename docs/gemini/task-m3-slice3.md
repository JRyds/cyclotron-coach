# Task: Milestone 3, slice 3 — the typed plan, its checks and the plan part of the package (no switch)

Name for this task: **m3-slice3**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**Build order: slice 2 must be merged into `claude/project-thread-rtr81y` first** (check `docs/HANDOFF.md` section 5:
item 9 ticked, and `git log origin/claude/project-thread-rtr81y` shows it). If it is not, stop and tell JP.

This is **slice 3 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth; read it whole). JP said
yes on 16 Dec to the whole of Milestone 3 and answered its four questions (Q1 to Q4: yes). Build exactly what is below.
Do not add, narrow or drop anything. Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10). Slice 1's task file (`docs/gemini/task-m3-slice1.md`) is the model for tone and
detail.

**What this slice is, in plain words:** the coach's plan card is defined as a typed, checked object; the app can reject a bad plan before it is ever stored; the plan section of what the coach is sent is built; and plan-capable calls get a bigger reply allowance. Nothing calls this from a live coach call yet (slice 5), so no page changes and no extra cost.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 10 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and the reports of the earlier M3 slices in `docs/reports/`.
4. Slice 1's and 2's reports and code: `cyclotron/calendar/_accept*.py`, `calendar/api.py` (`Plan`, `Preview`, `preview`, `window`, `latest_change_id`), `coach/_store.py`, `coach/_package.py`.
5. `cyclotron/coach/_schema.py`, `_checks.py` (`_figures`, `cited_path`, `action`), `_client.py` (`MAX_TOKENS`, `call`), `_parts.py`, `_flow.py` (`ask`), `house.md`, `methods.md` (Planning).
6. `cyclotron/activities/api.py`, `cyclotron/analysis/api.py`, `cyclotron/trends/api.py` (what is stored per ride: label, intent, minutes, load, RPE, the band of its efforts), `cyclotron/coach/tests/test_coach.py` (the fake client).
7. `docs/reviews/plan-sources-16-dec.md` and `docs/reviews/coaching-wording-16-dec.md` (what the coach may and may not say about plans).
8. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice3` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.3). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per commit.

## What to build (in `cyclotron/coach/`; files at most 300 lines, so split)

### A. `_plan.py`: the typed plan
Pydantic, `extra="forbid"`, sent by the coach as the existing JSON string in `Action.content`:
- `window` (`from`, `to`); `weeks`: each `{start (Monday), reason (one sentence, 1 to 300 characters), basis, figures}`; `workouts`: key to workout (use `calendar.Workout`; each distinct workout once); `changes`: `add` (date + workout key **or** library id), `move` (session id + date), `remove` (session id); `own_sessions`: `{session_id, reason}` (as in `calendar.Plan`).
- `basis` is `{"ride": <activity id>}` or `{"typical_week": true}`. `figures` is a list of dotted paths (as notes cite them).
- A function turns the coach's plan into `calendar.Plan` plus the week reasons. The card's stored proposal (what `_store.add_action` keeps in `proposal_json`) is `{"summary", "reason", "content": {"plan": <calendar.Plan as a dict>, "weeks": [...]}, "base_change_id": <int>}`. **The app writes `base_change_id`** (`calendar.latest_change_id` at the moment the card is stored), never the coach. Slice 4 reads exactly this shape; do not change it later without telling JP.

### B. `_plan_checks.py`: what the app refuses before a card is stored
Each problem is a plain sentence, collected and returned like `_checks.action` does, so the existing one retry says what was wrong:
1. The window is inside `calendar.window(today)`; any week start outside the window is refused (no "week 3 and 4").
2. **Every week has a basis (JP 16 Dec).** A `ride` basis must be an activity id in the package's last 14 days of rides, and the week must cite at least one figure path that is in the package (use `_checks._figures`/`cited_path`). `typical_week` is allowed only when the package shows no ride in the last 14 days. A week with neither is refused. At most two weeks.
3. Every date of a change lies inside the window and within a week the plan lists.
4. **Run `calendar.preview(athlete_id, plan, today)`** and add its problems (this checks every workout through `calendar.check_workout`, protected sessions, stale ids, the 40-change limit). An invalid workout never reaches a card.
5. At most one open plan card: if one is open the new card is still stored but the old one is closed as `superseded` by the caller (slice 5 does the closing; here only provide `supersede_open` use in the function `store_plan_card(athlete_id, message_id, ...)` which does both in order: store the new card, then supersede the older ones).

### C. The plan part of the package (`_package.py` + `_parts.py`, or a new `_plan_part.py`)
`plan_part(athlete_id, day)` returns, for the coach: the window; sessions from 14 days back to the window end (date, name, intent, planned minutes, source, matched ride id or missed) through `calendar.sessions`; calendar notes in the window (`calendar.notes`); the last 14 days of rides (id, date, intent, minutes, load, RPE); library workout names (`calendar.workouts`, so the coach reuses instead of duplicating); `base_change_id` = `calendar.latest_change_id`; and **this week's count of rides with Above threshold work.** **unknown:** which stored figure marks a ride as having Above threshold work. Find it in `analysis`/`trends`; write in the report which figure you used and where. If you cannot find a stored figure for it, send `null` for the count (never work it out from guesses) and say so in the report. Also add the sentence to `house.md` describing the plan content shape (what `_plan.py` is) at most 150 words, and the rule from the draft "Each week has a basis". Keep `plan_part` out of `activity_package` and `general_package` for now; slice 5 attaches it.

### D. Reply allowance for plan-capable calls
In `_client.call`, an optional `reply_tokens` argument (default `REPLY_TOKENS` 3000). A constant `PLAN_REPLY_TOKENS = 6000`; thinking allowance stays 12000. A module function `plan_capable(kind)` is true for `plan`, `chat` and `note`/`reply` when asked by the caller (slice 5 passes it). If a reply is cut off (stop reason `max_tokens`) on a plan-capable call, `BadReply` already stops it and nothing is saved; add the plain message "The coach ran out of room. Ask for one week." as the `CoachError` the athlete sees in that case (the retry is not used for a cut-off).

## Tests (fake client; no real call)
1. A good two-week plan passes and converts to `calendar.Plan` with the right week reasons; `base_change_id` is the newest change id and is written by the app.
2. Each refusal: week without a basis; ride id not in the package; no figure cited, or one not in the package; `typical_week` when there was a ride; a third week; a change date outside the window; a week outside the window; an invalid workout (nothing stored); a protected session; a stale or other athlete's session id.
3. The cut-off reply (stop reason `max_tokens`) on a plan-capable call: nothing stored, the plain message shown.
4. `plan_part` content on a seeded athlete: sessions, notes, rides, library names, change id; the Above-threshold count follows what you found, or is `null`.
5. The reply allowance is 6000 only when `plan_capable`; the existing 3000 elsewhere.
6. `lint-imports`: `coach` imports `calendar` only through `calendar.api`; `calendar` still imports nothing from `coach`.

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. Report any file above 280.
- **Version:** bump the patch/minor version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.3` to **`2.2.4`**; `tests/test_version.py` fails if they differ.
- **No page changes:** no click-through needed; write "no page changed" in the PR and report. Run the app once as in rules.md item 16 and say that it starts and `/calendar` and `/coach` open.
- No key is used and no real coach call is made by you; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`. Say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Slice 4 (card and Accept/Decline in `web`), 5 (switch on: nothing calls these checks from a live coach call yet), 6 (button).

## Handover
1. Report to `docs/reports/m3-slice3.md`: files read, what was built with files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says which slices are built); tick queue item 10 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code, all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: nothing is visible in this slice; only the one `house.md` paragraph describing the plan card's shape and the basis rule reads as intended.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice3.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
