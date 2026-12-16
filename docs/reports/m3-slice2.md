# Report: Milestone 3, slice 2 — coach tables and the conversation (`gemini/m3-slice2`, v2.2.3)

**Migration runner foreign-key finding:** `cyclotron/platform/_migrations.py` (`apply()`, lines 139–158) already executes `PRAGMA foreign_keys = OFF` outside the transaction before `BEGIN IMMEDIATE`, runs every SQL statement in the step, checks `PRAGMA foreign_key_check` before `COMMIT`, and restores `PRAGMA foreign_keys = ON` in `finally` (normal connections in `cyclotron/platform/_db.py` enable `PRAGMA foreign_keys = ON`). Because the runner already supports parent-table rebuilds safely, `cyclotron/coach/migrations/0002_plan.sql` uses the standard SQLite rebuild pattern without changing the runner or adding extra `PRAGMA` statements.

Built by Gemini on branch `gemini/m3-slice2` from `origin/claude/project-thread-rtr81y` (`409509c`, v2.2.2), following `docs/gemini/task-m3-slice2.md` and `docs/drafts/m3-coach-month.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. **No page changed.** **No Anthropic API key was used and no real coach call was made**; every coach test uses the `Fake` client of `cyclotron/coach/tests/test_coach.py`.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice2.md` — working rules and slice 2 spec (sections A–F, tests, v2.2.3, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 8 ticked (slice 1), queue item 9, Later items (coach wording tidy), live branch/draft/report state.
3. `docs/drafts/m3-coach-month.md` and `docs/reports/m3-slice1.md` — M3 source of truth (sections 4–11 including Q2–Q4 answers) and slice 1 report.
4. `cyclotron/coach/migrations/0001_coach.sql`, `cyclotron/platform/_migrations.py`, `cyclotron/platform/_db.py`, `cyclotron/coach/_store.py`, `_schema.py`, `_checks.py`, `_package.py`, `_flow.py`, `_chat.py`, `_client.py`, `_view.py` — existing coach tables, migration runner FK handling, store CRUD, schema/checks, conversation JSON, effort map, and page thread view.
5. `cyclotron/coach/house.md`, `cyclotron/coach/methods.md`, `docs/d2/coaching-methods.md`, `docs/d2/sports-science-reference.md` (section 11), `cyclotron/coach/tests/test_methods_text.py`, `cyclotron/coach/tests/test_coach.py`, `docs/d3/technical-design.md` (section 7.3) — coach text, D2 parity, reference sources, tests, and effort table.
6. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py` — 6 architecture contracts, version parity test, and PR checklist enforcement.

## 2. What was built (sections A to F)
- **A. Migration `cyclotron/coach/migrations/0002_plan.sql` (42 lines, commit `6851774`):**
  - Next free number in `cyclotron/coach/migrations/` was `0002` (only `0001_coach.sql` existed).
  - Rebuilds `coach_threads` (adding `'plan'` to `kind`) and `coach_actions` (adding `'plan'` to `kind` and `'superseded'` to `status`), preserving all columns, rows, IDs, `coach_threads_one_per_activity`, `coach_threads_by_athlete`, `coach_actions_by_athlete`, and foreign keys from `coach_messages` and `coach_actions`.
- **B. Coach store (`cyclotron/coach/_store.py`, 196 lines, commit `292d514`):**
  - `decide(athlete_id, action_id, status)` now validates and accepts `superseded` as well as `accepted` and `declined` (still only from `open`).
  - Added `open_actions(athlete_id, kind)` and `supersede_open(athlete_id, kind)` (closes the athlete's open actions of that kind as `superseded`).
  - `messages(athlete_id, thread_id)` now attaches `actions` (`id`, `kind`, `summary`, `status`) to each message; `_view.thread()` continues to attach full action records for pages unchanged.
- **C. Card status in conversation (`cyclotron/coach/_package.py`, 210 lines, commit `59e2f47`):**
  - Each coach message with a card now carries `card: {"kind", "summary", "status"}` in the uncached conversation JSON block (`content[2]`).
  - Messages without a card (and athlete messages) are byte-for-byte unchanged, and cached blocks (`content[0]`, `content[1]`) are unchanged.
- **D. Coach text (commits `d146878`, `433872b`):**
  - `cyclotron/coach/house.md` (49 lines): added `plan` kind placeholder (no content shape yet), card status visibility in `conversation`, rule against re-offering a declined card unchanged, and "One at a time (at most one open `plan` card)". **Word count:** 587 → 630 (**+43 words**, ~56 tokens; cap 90 words).
  - `cyclotron/coach/methods.md` (148 lines) and `docs/d2/coaching-methods.md` (154 lines), identical text: added the three agreed Q2–Q4 planning bullets in order (no "hard" for the band, no sources, no numbers other than the existing 5%):
    - Q2: *"With no dated goal, alternate base and build: after a stretch of build go back to base, and move to build when decoupling on long steady rides stays under 5%. No published rule gives block lengths; say so."*
    - Q3: *"Suggest a test only when the signs say so (for example the app's own flags), never on a timer."*
    - Q4: *"A missed session with Above threshold work is dropped, not squeezed in next to another; name a pattern of misses and ask what is behind it. This is our way of working, not a published rule; say so."*
  - **Coach wording tidy (from `docs/TRACKER.md` Later items):** in both `cyclotron/coach/methods.md` and `docs/d2/coaching-methods.md`, `"next to hard rides"` → `"next to rides with Above threshold work"` and `"reviews of heavy lifting"` → `"a review of heavy lifting"`. Removed the `"next to hard rides"` exception from `cyclotron/coach/tests/test_methods_text.py`.
  - **Word/token budget:** `methods.md` 3,515 → 3,617 (**+102 words**, ~133 tokens; +98 from Q2–Q4 and +4 from tidy). Combined net across `house.md` and `methods.md`: **+145 words (~189 net tokens)**, well under the 300 net token limit.
  - Added Q2–Q4 source/design rows to `docs/d2/sports-science-reference.md` section 11 table (never in `methods.md`).
- **E. Effort row (`cyclotron/coach/_client.py`, 157 lines; `docs/d3/technical-design.md`, 544 lines; commit `a414207`):**
  - Added `"plan": "high"` to `EFFORTS` and updated D3 section 7.3 `Effort` table row in the same commit.
- **F. `ACTION_KINDS` and `PLAN_ON` guard (`cyclotron/coach/_schema.py`, 70 lines; `cyclotron/coach/_checks.py`, 124 lines; commit `a0e9144`):**
  - Added `"plan"` to `ACTION_KINDS` and `Action.kind` description.
  - Added `PLAN_ON = False` in `_checks.py`; `_checks.action` refuses `plan` cards with `"plan cards are not switched on yet"` while `PLAN_ON` is false.
- **Version bump (`pyproject.toml`, `cyclotron/platform/api.py`, commit `fb3f982`):** bumped `2.2.2` → `2.2.3`.

## 3. Tests added (commit `776b8b2`)
- `tests/test_coach_migration.py` (119 lines): migrates a step-1 DB holding threads of all 6 old kinds, packages, calls, messages, and actions of every kind and status; verifies every row/id preserved, `plan` threads/actions and `superseded` insertable, `coach_threads_one_per_activity` still enforced, `PRAGMA foreign_key_check` clean, and older code (step 1 only) raises `MigrationError`.
- `cyclotron/coach/tests/test_plan_slice2.py` (121 lines): tests `decide(..., "superseded")`, `supersede_open` / `open_actions` with two-athlete and kind isolation, conversation card status (`open`, `accepted`, `declined`) via `Fake` client with plain messages and cached blocks unchanged, `PLAN_ON = False` refusal + retry, and `EFFORTS["plan"] == "high"` / `_client.effort("plan") == "high"`.
- `cyclotron/coach/tests/test_methods_text.py` (113 lines): updated for Q2–Q4 uniqueness, removed `"next to hard rides"` exception, verified wording tidy, checked `methods.md` and `house.md` word budgets, and checked `system("note")` includes the new `house.md` rules.

## 4. Commits on `gemini/m3-slice2`
1. `6851774` — `Add coach migration 0002 for plan kind and superseded status`
2. `292d514` — `Add supersede_open, open_actions, and message actions to coach store`
3. `59e2f47` — `Include card status on coach messages in conversation JSON`
4. `d146878` — `Document plan kind and card status rules in house.md`
5. `433872b` — `Add Q2-Q4 planning rules and wording tidy to methods.md and D2`
6. `a414207` — `Add plan effort row (high) to coach client and D3 section 7.3`
7. `a0e9144` — `Add plan to ACTION_KINDS and guard behind PLAN_ON = False`
8. `776b8b2` — `Add tests for M3 slice 2 migration, store, conversation cards, PLAN_ON, effort, and methods text`
9. `fb3f982` — `Bump version to 2.2.3 for Milestone 3 slice 2`
10. `b13db0b` — `Apply ruff formatting to M3 slice 2 files`
11. *(this commit)* — `Add m3-slice2 report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from the repo root:
- `ruff format .`: `306 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 259 files, 931 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `390 passed, 1 warning in 109.10s (0:01:49)`
- **Files above 280 lines (touched/added in this slice):** none among code, test, or coach markdown files (largest touched code file is `_package.py` at 210 lines, `_store.py` at 196 lines). The two pre-existing D2/D3 reference docs touched are `docs/d2/sports-science-reference.md` (471 lines) and `docs/d3/technical-design.md` (544 lines).
- **App startup & page smoke check:** no page changed; started `uvicorn cyclotron.web.api:create_app --factory --port 8751` against an empty temp `CYCLOTRON_DATA_DIR`, signed up and onboarded a test athlete, and verified `/calendar` (HTTP 200), `/coach` (HTTP 200), and `/settings` (HTTP 200, version `2.2.3` displayed).

## 6. Differences from task file & what could not be checked
- **Differences:** None. Migration file is `0002_plan.sql` (the next free number after `0001_coach.sql`, as noted in section A of the task file).
- **Could not check:** No real Anthropic API key or live coach call was used (all coach tests use `Fake`), and plan cards remain switched off (`PLAN_ON = False`) until slice 5, so live model adherence to the new `house.md` and `methods.md` rules is unchecked here.
