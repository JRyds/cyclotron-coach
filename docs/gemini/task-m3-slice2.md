# Task: Milestone 3, slice 2 — coach tables and the conversation (no plan yet)

Name for this task: **m3-slice2**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**Build order: slice 1 must be merged into `claude/project-thread-rtr81y` first** (check `docs/HANDOFF.md` section 5:
item 8 ticked, and `git log origin/claude/project-thread-rtr81y` shows it). If it is not, stop and tell JP.

This is **slice 2 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth; read it whole). JP said
yes on 16 Dec to the whole of Milestone 3 and answered its four questions (Q1 to Q4: yes). Build exactly what is below.
Do not add, narrow or drop anything. Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10). Slice 1's task file (`docs/gemini/task-m3-slice1.md`) is the model for tone and
detail.

**What this slice is, in plain words:** the coach's database learns about plan cards, a card can be closed as "superseded", and the coach is told what the rider decided on each card (accepted or declined). The three agreed planning sentences (Q2 to Q4) go into the coach text. The coach still cannot write a plan card, and nothing changes on any page. Costs a few tokens per call, nothing else.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 9 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and the reports of the earlier M3 slices in `docs/reports/`.
4. `cyclotron/coach/migrations/0001_coach.sql`, `cyclotron/platform/_migrations.py` and `cyclotron/platform/_db.py` (how a migration runs, whether foreign keys are on), `cyclotron/coach/_store.py`, `_schema.py`, `_checks.py`, `_package.py` (`conversation()`), `_flow.py` (`_save_note`), `_chat.py` (`decide`), `_client.py` (`EFFORTS`), `_view.py`.
5. `cyclotron/coach/house.md` (lines 35 to 45, the actions), `cyclotron/coach/methods.md` (the Planning section), `docs/d2/coaching-methods.md`, `cyclotron/coach/tests/test_methods_text.py` and `test_coach.py` (the fake client, `test_methods_text_is_d2s`), `docs/d3/technical-design.md` section 7.3 (the effort table).
6. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice2` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.2). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per commit.

## What to build

### A. Migration `cyclotron/coach/migrations/0003_plan.sql` (check the next free number; it may be `0002`)
`coach_threads.kind` and `coach_actions.kind` are fixed lists in table checks (`0001_coach.sql` lines 5 and 62). Rebuild both tables with `plan` added to both lists and `superseded` added to the action `status` list; every existing column, index and row is kept (the unique index `coach_threads_one_per_activity` and `coach_threads_by_athlete`, `coach_actions_by_athlete`, and the foreign keys from `coach_messages` and `coach_actions` still work).
**First find out how the runner treats foreign keys** (`_migrations.py`, `_db.open_connection`) and **write the finding at the top of the report.** Dropping a parent table with rows in a child table is refused with keys on. If the runner already allows it, use it. Otherwise use `PRAGMA defer_foreign_keys = ON;` at the start of the migration (it works inside a transaction and is checked at commit, when the rebuilt tables hold the same ids again). If neither works **stop and report to JP**; do not change the runner or turn foreign keys off for the whole database. Whatever you use, `PRAGMA foreign_key_check` must pass (the runner does it before commit).

### B. Store (`_store.py`, keep at most 300 lines; split into `_store_actions.py` if needed)
- `decide(athlete_id, action_id, status)` accepts `superseded` as well as `accepted` and `declined` (still only from `open`).
- `supersede_open(athlete_id, kind)`: closes the athlete's open actions of that kind as `superseded` (used later when a revised plan card arrives; here only built and tested). `open_actions(athlete_id, kind)` lists them.
- Messages come back with their actions attached (`actions` list: `id`, `kind`, `summary`, `status`) so `_package.conversation` can show them; do not break `_view.thread()`, which already attaches actions for the page.

### C. The coach is told what the rider decided (`_package.conversation`)
Today a card is stripped from the stored note body (`_flow._save_note` uses `exclude={"action"}`) and the coach never learns the answer. Each coach message that has a card now carries `card: {kind, summary, status}` (status: open, accepted, declined, superseded) in the conversation JSON. The conversation block is the uncached third block, so this does not change the cached blocks. A message without a card is byte-for-byte as before.

### D. Coach text
1. **`house.md` (lines 39 to 42):** add the `plan` kind (one line: "plan: a proposed plan; its content is described when plans are switched on" — do **not** describe the content shape yet; slice 3 does), say that each card's status (open, accepted, declined, superseded) is visible in the conversation, that a declined card is not offered again unchanged, and that "One at a time" means one open plan card. At most 90 words added; count them. `house.md` is sent with every call.
2. **`methods.md` and `docs/d2/coaching-methods.md`, Planning section, identical text** (the equality test must pass). Three agreed pieces (draft section 11), in this order, wording yours but kept this short and in plain words, never "hard" for the top band (use "Above threshold"), no sources and no numbers other than the 5% already in the file:
   - **Q2 (about 40 tokens):** with no dated goal, after a stretch of build go back to base, and move to build when decoupling stays under 5%; no published rule gives block lengths, say so.
   - **Q3 (about 25 tokens):** suggest a test only when the signs say so (for example the app's own flags), never on a timer.
   - **Q4 (about 40 tokens):** a missed session with Above threshold work is dropped, not squeezed in next to another; a pattern of misses is named and asked about. This is our way of working; no published rule, say so.
   Sources go in `docs/d2/sports-science-reference.md` (section 11 table), never in `methods.md` (it is sent). Show the three exact sentences in the PR under "Only JP can judge".
3. **Coach wording tidy (from `docs/TRACKER.md` Later items):** "next to hard rides" becomes "next to rides with Above threshold work"; "reviews of heavy lifting" becomes "a review of heavy lifting". Update the exception in `test_methods_text.py`. List it in the report as the tidy, so JP sees it.

### E. Effort row
`EFFORTS` in `_client.py` gets `"plan": "high"`. Update the table in `docs/d3/technical-design.md` section 7.3 in the same commit.

### F. `_schema.ACTION_KINDS` gets `plan`; the coach still cannot use it
`_checks.action` refuses a `plan` card with the problem "plan cards are not switched on yet" while a module constant `PLAN_ON = False` (in `_checks.py`) is false. Slice 5 flips it. The plan content shape and its checks are slice 3.

## Tests
1. Migration: a database at the old step with threads, messages, packages, calls and actions of every kind and status keeps every row and id; `plan` threads and actions and `superseded` can then be inserted; the old unique index still stops a second activity thread; `foreign_key_check` is clean; an older code image still refuses the newer database (existing runner rule).
2. `decide` to `superseded`; `supersede_open` closes only that athlete's open actions of that kind; two athletes stay apart.
3. The coach sees "declined" and "accepted" and "open" on its earlier message in the next call's conversation (fake client, look at what it was sent); a message without a card is unchanged.
4. `PLAN_ON` false: a reply with a `plan` action is refused with that problem and retried as today.
5. `EFFORTS["plan"] == "high"` and `_client.effort("plan")` works.
6. Methods tests: each new sentence once in `methods.md`, equality with D2 still passes, no `<!--`, no `http`, no study names, no "hard" for the band, word count within the budget you state in the report (about 105 + 90 tokens; stop and report if it is over 300 net).

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. Report any file above 280.
- **Version:** bump the patch/minor version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.2` to **`2.2.3`**; `tests/test_version.py` fails if they differ.
- **No page changes:** no click-through needed; write "no page changed" in the PR and report. Run the app once as in rules.md item 16 and say that it starts and `/calendar` and `/coach` open.
- No key is used and no real coach call is made by you; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`. Say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Slice 3 (typed plan, checks, package part, reply allowance), 4 (card in `web`), 5 (switch on), 6 (Plan ahead button). Here no plan card can be written by the coach yet.

## Handover
1. Report to `docs/reports/m3-slice2.md`: files read, what was built with files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says which slices are built); tick queue item 9 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code, all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: the three new planning sentences (Q2 to Q4) read as plain English and say what JP agreed; the one `house.md` paragraph is short enough.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice2.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
