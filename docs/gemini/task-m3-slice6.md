# Task: Milestone 3, slice 6 — the Plan ahead button on the Calendar

Name for this task: **m3-slice6**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**Build order: slice 5 must be merged into `claude/project-thread-rtr81y` first** (check `docs/HANDOFF.md` section 5:
item 12 ticked, and `git log origin/claude/project-thread-rtr81y` shows it). If it is not, stop and tell JP.

This is **slice 6 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth; read it whole). JP said
yes on 16 Dec to the whole of Milestone 3 and answered its four questions (Q1 to Q4: yes). Build exactly what is below.
Do not add, narrow or drop anything. Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10). Slice 1's task file (`docs/gemini/task-m3-slice1.md`) is the model for tone and
detail.

**What this slice is, in plain words:** one button on the Calendar page, "Plan ahead". It opens a planning chat; no call is made until the rider presses Send. This is JP's answer to question 1 of the draft (yes), and the way in for riders below input level suggestions.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 13 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and the reports of the earlier M3 slices in `docs/reports/`.
4. Slices 1 to 5 reports and code; `cyclotron/coach/_chat.py` (`chat`, kind `plan`), `_view.py` (`chats`, `thread`), `_store.py` (`new_thread`, `thread_row`).
5. `cyclotron/web/_coach_chat.py`, `web/templates/coach.html`, `calendar.html`, `web/_calendar.py`, `_calendar_view.py`, and **v1's final calendar page** (`origin/main`, `app/templates/`, `app/static/style.css`) for button placement (rule 11, side by side).
6. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice6` from `origin/claude/project-thread-rtr81y`** (latest, version 2.3.0). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per commit.

## What to build

### A. The button
On the Calendar page, one "Plan ahead" button in the same row as the existing calendar buttons (placement and style from v1 and the M2 calendar). It is a plain link/form `POST /calendar/plan-ahead` that makes a new thread of kind `plan` (no call, no cost) and redirects to `/coach?thread=<id>`. Add `coach.new_plan_thread(athlete_id)` (a thin function over `_store.new_thread(..., "plan")`; `coach` stays the only module that touches its tables).

### B. The planning chat
The existing Coach chat page opens that thread. For a `plan` thread show a one-line heading "Plan ahead" and one line of plain help under the box: "Ask the coach to plan up to the end of next week. Nothing is sent until you press Send." The first message is whatever the rider types (suggest nothing for them; no pre-filled prompt). Send calls `coach.chat(..., thread_id)` as slice 5 built (call kind `plan`). `coach.chats()` lists `plan` threads too, titled "Plan ahead: <first words>", so the rider finds them again.

### C. No input-level limit
The button works at every input level (the rider asked), and the plan part is sent in `plan` threads at every level (slice 5).

### D. Disabled when the coach is paused or no key
If `coach.paused_reason()` is set or there is no key, the button still opens the chat but Send shows the existing plain message (as other chats do). No new text.

## Tests
1. `POST /calendar/plan-ahead` creates one `plan` thread for the athlete, writes no message, makes no call (fake client: zero calls), and redirects to it; another athlete cannot open it.
2. The chat page for a plan thread shows the heading and help line; a general thread does not.
3. Send in a plan thread at input level `questions` (not suggestions) calls the coach with the plan part and a valid card is stored (fake client); the same text in a general chat at that level gets no plan part (slice 5 rule).
4. `coach.chats()` includes plan threads with the title.
5. The Calendar button appears once, on the current month and when browsing other months; phone and laptop width click-through yourself (rules.md item 16).

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. Report any file above 280.
- **Version:** bump the patch/minor version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.3.0` to **`2.3.1`**; `tests/test_version.py` fails if they differ.
- **Page changes:** click through the Calendar and the planning chat at a phone-sized and a laptop-sized window; no errors in the browser console, no error pages. Put numbered "click this, expect that" steps in the PR.
- No key is used and no real coach call is made by you; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`. Say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Milestone 4 (push to the Edge through Intervals.icu) and Milestone 5. Nothing else is queued.

## Handover
1. Report to `docs/reports/m3-slice6.md`: files read, what was built with files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says which slices are built); tick queue item 13 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code, all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: (1) where the button sits next to v1's Calendar; (2) whether "Plan ahead" is the right name and the one help line reads right; (3) a real planning chat on his rides. Why only JP: look and feel and his real coach.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice6.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
