# Report: Milestone 3, slice 5 — switch it on: the coach writes plan cards (`gemini/m3-slice5`, v2.3.0)

Built by Gemini on branch `gemini/m3-slice5` from `origin/claude/project-thread-rtr81y` (`d275739`, v2.2.5), following `docs/gemini/task-m3-slice5.md` and `docs/drafts/m3-coach-month.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. **No Anthropic API key was used and no real coach call was made**; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice5.md` — working rules and slice 5 spec (sections A–E, 9 test areas, v2.3.0, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 11 (slice 4) ticked, queue item 12, live state.
3. `docs/drafts/m3-coach-month.md`, `docs/reports/m3-slice1.md` to `m3-slice4.md` — M3 source of truth and slice 1–4 build reports.
4. `cyclotron/calendar/api.py`, `_accept.py`, `cyclotron/coach/_plan.py`, `_plan_checks.py`, `_plan_part.py`, `_store.py` — calendar `Plan`/`preview`/`accept`/`Stale`/`Refused`, `CoachPlan`, `check_plan`, atomic `store_plan_card`, `plan_part`.
5. `cyclotron/coach/_flow.py`, `_chat.py`, `_package.py`, `_client.py`, `_checks.py`, `_schema.py`, `house.md`, `methods.md` — coach flow, chat, package cache order, client efforts/token allowances, action checks, and system text.
6. `docs/d3/technical-design.md` (sections 7.1, 7.2, 7.3, 12), `cyclotron/web/_coach_chat.py`, `cyclotron/coach/_view.py`, `cyclotron/web/_plan_card.py`, `cyclotron/web/templates/_plan_card.html` — D3 flow/cost, chat routes, plan card view and template.
7. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py` — 6 architecture contracts, version parity check, and PR rules check.

## 2. What was built (sections A to E)
- **A. Plan cards from Coach chat (`cyclotron/coach/_checks.py`, 191 lines; `cyclotron/coach/_chat.py`, 135 lines; `cyclotron/coach/_client.py`, 175 lines; commits `9206d4b`, `84290db`):**
  - Switched `PLAN_ON = True` in `_checks.py` and wired `_checks.action` to run `_plan_checks.check_plan(athlete_id, c, package, known, today)` (refusing a `plan` card if `"plan"` was not sent in `package`).
  - Extended `chat(athlete_id, text, thread_id=None, kind="general")` to accept `kind="plan"` (for slice 6's Plan ahead button and plan threads). In a `plan` thread the call kind sent to `_client.call` is `"plan"` (effort `high`, 6,000-token reply allowance); in a `general` thread it remains `"chat"`.
  - Attaches `plan_part(athlete_id, day)` under the key `"plan"` (and enables the 6,000-token reply allowance) at input level `suggestions` and in `plan` threads only. Valid plan cards are stored via `_plan_checks.store_plan_card` (app-set `base_change_id`, older open plan cards superseded); refused cards retry once with the reasons.
- **B. Small plan card after a ride at `suggestions` level (`cyclotron/coach/_flow.py`, 216 lines; `cyclotron/coach/_client.py`, 175 lines; commits `9206d4b`, `84290db`):**
  - Added `"check"` to `PLAN_CAPABLE_KINDS` (confirmed by JP before building), gated by `allow_plan=True` at input level `suggestions` only, so direct notes returned from `_flow.start` as well as notes from `_flow.answer` (and `_flow.reply`) receive `package["plan"]` and the 6,000-token reply allowance.
  - Added `save_action` in `_flow.py` (shared by `_flow.py` and `_chat.py`) so `plan` actions go through `store_plan_card`. At `reviews only` and `questions` levels, the activity package is byte-identical to before this slice and uses the 3,000-token reply allowance.
- **C. Coach text (`house.md` / `methods.md`):**
  - Nothing was needed (0 words added). Slice 2 and slice 3 already cover the `plan` content shape, `plan.window`/`plan.rides` basis rules, `own_sessions`, card status visibility, Q2–Q4 planning rules, and D2 parity.
- **D. Cost and checks (`docs/d3/technical-design.md`, 546 lines; commits `454cdbb`, `18aec02`):**
  - Kept the slice 3 cut-off message (`"The coach ran out of room. Ask for one week."`) and existing `coach_calls` recording for `plan` calls.
  - Added the D3 section 12 note stating plainly that `input_tokens=10`, `cache_write_tokens=100`, `cache_read_tokens=0`, `output_tokens=5` are fake-client placeholder numbers (not a real estimate) and that real figures come from `coach_calls` on JP's server.
- **Review fix — next-day ride-note plan cards (`cyclotron/coach/_flow.py`, 216 lines; `cyclotron/coach/_checks.py`, 192 lines; commit `defffc4`):**
  - `_flow._context` now builds `package["plan"]` with `_package.today(athlete_id)` (real today) while keeping the ride's date for everything else in the note.
  - `_checks.action` (`plan` branch) now runs `check_plan` against `date.fromisoformat(package["plan"]["window"]["from"])` (real today) so a ride coached on a later day produces a valid, acceptable plan card.
- **E. Slice 4 review fixes (commits `9f1a10c`, `dbbed65`):**
  - **E1 (`cyclotron/web/_plan_card.py`, 206 lines):** in `build_view` (called by `enrich_card`), set `show_decline = True` in the `if is_stale:` branch so a stale open plan card keeps its notice, hides Accept, and offers Decline; posting Decline closes the card as `declined` without touching the Calendar.
  - **E2 (`cyclotron/coach/_chat.py`, 135 lines):** in `_apply` (`kind == "test"` with `date` and `workout`), catch `calendar.Stale`, mark the card `superseded`, log it, and raise `CoachError` with the plain stale message.
- **Version bump (`pyproject.toml`, `cyclotron/platform/api.py`, commit `c7a1262`):** bumped `2.2.5` → `2.3.0`.

## 3. Decisions for JP
1. **Lower-input-level general chats (`reviews only` and `questions`):** Following draft section 6.3, `plan_part` is attached only at input level `suggestions` and in `plan` threads. A rider at `reviews only` or `questions` who types `"plan next week"` in a `general` Coach chat gets a plain reply (no plan card, zero extra tokens). **Recommendation:** keep this as built; slice 6's **Plan ahead** button on the Calendar opens a `plan` thread so riders at any input level can ask for a plan card on demand without paying extra tokens on ordinary chats.

## 4. Tests added (fake client only; no real coach call)
- `cyclotron/coach/tests/test_plan_slice5.py` (232 lines):
  1. Chat at `suggestions` level (`general` -> `chat` call kind, `plan` thread -> `plan` call kind with `high` effort), `package["plan"]["rides"]` verified, `base_change_id` stored, Calendar untouched until Accept, `coach_calls` `plan` row with token counts.
  2. Bad workout retries once with reasons and succeeds; missing basis figure and stale session id fail twice and save nothing.
  3. Second plan card supersedes the first open one; declined card appears as `declined` in the next call's conversation JSON.
  4. Post-ride note at `suggestions` level carries a plan card with `package["plan"]["rides"]` and 6,000 tokens; `questions` and `reviews only` send a byte-identical `activity_package` without `"plan"` and 3,000 tokens.
  5. `plan_part` and 6,000-token allowance only at `suggestions` level and in `plan` threads.
  6. E2 unit test: dated `test` card whose `calendar.accept` raises `calendar.Stale` raises `CoachError` with the plain stale message, supersedes the card, and schedules nothing.
- `tests/test_plan_slice5_e2e.py` (196 lines): end-to-end fake client → `/coach` POST → plan card → `/cards/<id>` Accept → session appears on `/calendar`, plus next-day ride-note plan card test (Monday 5 Jan ride coached on Tuesday 6 Jan: sent window starts `2026-01-06`, card view shows Accept with no notice, and Accept puts the session on the Calendar). (Placed in `tests/` so `cyclotron/web/tests/` stays strictly on public `api.py` imports for `lint-imports`.)
- `cyclotron/web/tests/test_plan_slice5_web.py` (125 lines): E1 stale plan card shows stale notice, no Accept, and Decline button; Decline closes card as `declined`, removes Calendar band, and leaves Calendar unchanged; fresh card shows both buttons; E2 dated test card `calendar.Stale` via `/cards/<id>` shows plain stale flash message (no error page), supersedes card, and schedules nothing.
- Updated existing tests for slice 5 behaviour: `test_plan_slice2.py` (asserts `PLAN_ON is True` and monkeypatches `False` to test the guard), `test_plan_slice3.py` (`"check"` in `plan_capable`), and `test_plan_card.py` (E1 stale card shows `>Decline<`).

## 5. Commits on `gemini/m3-slice5`
1. `9206d4b` — `Switch on PLAN_ON, run plan checks in _checks.action, and allow check plan tokens`
2. `84290db` — `Attach plan_part and store plan cards in Coach chat and ride notes`
3. `9f1a10c` — `Show Decline button on stale plan cards so riders can dismiss them (M3 slice 5 E1)`
4. `dbbed65` — `Catch calendar.Stale on dated test card Accept and supersede cleanly (M3 slice 5 E2)`
5. `454cdbb` — `Document fake-client plan call token counts in D3 section 12`
6. `f7c963c` — `Add fake-client and web tests for M3 slice 5 and E1/E2 fixes`
7. `c7a1262` — `Bump version to 2.3.0 for Milestone 3 slice 5`
8. `ddf638d` — `Apply ruff formatting and import order to slice 5 tests`
9. `35f7d12` — `Add m3-slice5 report and update HANDOFF and TRACKER`
10. `defffc4` — `Build and check ride-note plan cards against real today, not the ride date`
11. `18aec02` — `Clarify D3 section 12 plan token numbers are fake-client placeholders`
12. `5fbf1ee` — `Test ride-note plan card coached on the next day uses real today`
13. *(this commit)* — `Update m3-slice5 report and TRACKER with review fix outputs`

## 6. Checks run (real output)
All run from the repo root:
- `ruff format .`: `321 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 270 files, 1037 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `419 passed, 1 warning in 118.13s (0:01:58)`
- **Files above 280 lines (touched/added):** none among code or test files (largest is `cyclotron/web/tests/test_plan_card.py` at 255 lines, `test_plan_slice3.py` 250, `test_plan_slice5.py` 233, `_flow.py` 216, `_plan_card.py` 206, `test_plan_slice5_e2e.py` 196, `_checks.py` 192, `_client.py` 175, `_chat.py` 135, `test_plan_slice5_web.py` 125). Pre-existing `docs/d3/technical-design.md` is 546 lines.
- **Browser click-through (laptop 1280×800 and phone 390×844, seeded via `tools/seed_plan_card.py`, zero console errors, zero horizontal overflow):**
  - `/coach?thread=1` at 1280×800 and 390×844: plan card (`"Two-week aerobic and VO2 build"`) rendered inside the coach reply with Added (3 interactive step charts), Moved or changed (`your own session` + reason), Removed, and Accept/Decline buttons; 0 overflowing elements.
  - `/calendar` at 1280×800 and 390×844: `"The coach proposed a plan"` band rendered above the month grid; clicking Accept flashed `"Plan accepted: 3 sessions added."`, removed the band, and placed the 3 added + 1 moved sessions on the month grid (removed session cleared).
  - `/settings`: displayed `CycloTron Coach 2.3.0`.

## 7. Differences from task file & what could not be checked
- **Differences:** Added `"check"` to `_client.PLAN_CAPABLE_KINDS` (still gated by `allow_plan=True` at `suggestions` level only, approved by JP before building) so direct notes returned from `_flow.start` get the 6,000-token allowance alongside `_flow.answer`. Placed the fake-client web end-to-end test in `tests/test_plan_slice5_e2e.py` so `cyclotron/web/tests/` keeps only public `api.py` imports.
- **Could not check:** No Anthropic API key was used and no real coach call was made; real model plan quality, real wording tone, and real token costs from `coach_calls` on JP's server are unchecked here.
