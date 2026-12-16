# Report: Milestone 3, slice 3 — typed plan, plan checks, plan package part and reply allowance (`gemini/m3-slice3`, v2.2.4)

**Above-threshold stored figure finding:** Every processed activity bundle in `analysis` stores `bundle["bands"] = {"basis": "power" | "hr", "low_s": ..., "high_s": ..., "above_s": ...}` (`cyclotron/analysis/_process.py`, `bands()`, lines 50–59 and 134), which `trends` also reads directly (`cyclotron/trends/_history.py`, line 59) to compute `above_7d_s` and `above_4w_s` (`above_s` is seconds in Power Z5–Z7 when power and FTP exist, else HR Z5). `plan_part` counts this ISO week's cycling rides where `(bundle["bands"].get("above_s") or 0) > 0`. No minimum-seconds threshold was invented. If rides exist this week with no stored `bands` (`None`), `this_week_above_threshold_rides` is `null` (`None`); if no rides exist this week, it is `0`.

Built by Gemini on branch `gemini/m3-slice3` from `origin/claude/project-thread-rtr81y` (`a31abb0`, v2.2.3), following `docs/gemini/task-m3-slice3.md` and `docs/drafts/m3-coach-month.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. **No page changed.** **No Anthropic API key was used and no real coach call was made**; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice3.md` — working rules and slice 3 spec (sections A–D, 6 test areas, v2.2.4, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 9 (slice 2) ticked, queue item 10, Later items (Above-threshold rides in package), live branch/draft/report state.
3. `docs/drafts/m3-coach-month.md`, `docs/reports/m3-slice1.md`, `docs/reports/m3-slice2.md` — M3 source of truth and slice 1–2 build reports.
4. `cyclotron/calendar/_accept.py`, `_accept_plan.py`, `_view.py`, `_notes.py`, `_workout_store.py`, `_sessions.py`, `_check_targets.py`, `api.py`, `cyclotron/coach/_store.py`, `_package.py` — calendar `Plan`, `preview`, `window`, `latest_change_id`, `sessions`, `notes`, `workouts`, coach store and package.
5. `cyclotron/coach/_schema.py`, `_checks.py`, `_client.py`, `_parts.py`, `_flow.py`, `house.md`, `methods.md`, `tests/test_methods_text.py`, `tests/test_coach.py` — reply schemas, figure/action checks, Anthropic client, flow retry loop, coach text, and fake client.
6. `cyclotron/activities/api.py`, `cyclotron/analysis/api.py`, `_process.py`, `_cycling.py`, `_hr_check.py`, `cyclotron/trends/api.py`, `cyclotron/science/_ride_parts.py` — stored per-ride figures and `bands.above_s`.
7. `docs/reviews/coaching-wording-16-dec.md` — approved coach wording (`docs/reviews/plan-sources-16-dec.md` was not present in the repo; JP confirmed proceeding without it).
8. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py` — 6 architecture contracts, version parity test, and PR checklist enforcement.

## 2. What was built (sections A to D)
- **A. Typed plan (`cyclotron/coach/_plan.py`, 157 lines, commit `cae8be4`):**
  - Pydantic models with `extra="forbid"`: `PlanWindow` (`from`/`to`), `RideBasis` (`{"ride": <id>}`), `TypicalWeekBasis` (`{"typical_week": true}`), `PlanWeek` (Monday `start`, `reason` 1–300 chars, `basis`, `figures`), `AddChange`, `MoveChange`, `RemoveChange`, `OwnSession`, and `CoachPlan`.
  - `to_calendar_plan(coach_plan)` converts `CoachPlan` to `(calendar.Plan, weeks)`.
  - `build_proposal(summary, reason, coach_plan, base_change_id)` produces the exact stored `proposal_json` shape `{"summary", "reason", "content": {"plan": <calendar.Plan dict>, "weeks": [...]}, "base_change_id": <int>}`, with `base_change_id` written by the app.
- **B. Plan checks and `store_plan_card` (`cyclotron/coach/_plan_checks.py`, 118 lines; `cyclotron/coach/_store.py`, 203 lines; commit `082509c`):**
  - `check_plan(athlete_id, raw_content, package, known, today)` collects plain-sentence problems: window inside `calendar.window(today)`, at most 2 weeks, week overlap within the window (handling mid-week Monday starts), ride basis in package's last 14 days + at least one valid cited figure via `_checks._figures`, `typical_week` allowed only when no ride exists in the last 14 days, every change date inside listed weeks, and full `calendar.preview(athlete_id, cal_plan, today)` checks (workout validation, protected/past/matched/athlete sessions, stale or other-athlete ids, 40-change limit).
  - Added optional `exclude_id: int | None = None` to `_store.supersede_open` (agreed with JP) and `store_plan_card(athlete_id, message_id, summary, reason, coach_plan)` which writes `base_change_id = calendar.latest_change_id(athlete_id)`, stores the new card, and supersedes older open plan cards.
- **C. Plan package part and `house.md` (`cyclotron/coach/_plan_part.py`, 82 lines; `cyclotron/coach/_package.py`, 211 lines; `cyclotron/coach/house.md`, 49 lines; commit `686c977`):**
  - `plan_part(athlete_id, day)` returns `window`, `sessions` (14 days back through window end via `calendar.sessions`), `notes` (in window via `calendar.notes`), `rides` (last 14 days: `id`, `date`, `intent`, `minutes`, `load`, `rpe`), `library_workouts` (`calendar.workouts`), `base_change_id`, and `this_week_above_threshold_rides` from stored `bundle["bands"]["above_s"]`. Re-exported from `_package.py` and kept out of `activity_package` and `general_package` until slice 5.
  - Updated `house.md` line 41 with the `plan` content shape and the "Each week has a basis" rule: 630 → 748 words (**+118 words**, under the 150-word cap).
- **D. Reply allowance and cut-off handling (`cyclotron/coach/_client.py`, 175 lines; `cyclotron/coach/_flow.py`, 180 lines; commit `1a7d615`):**
  - Added `PLAN_REPLY_TOKENS = 6000`, `plan_capable(kind)` (`True` for `plan`, `chat`, `note`, `reply`), `reply_tokens: int = REPLY_TOKENS` in `_client.call` (thinking stays `12000`), and `stop_reason` on `BadReply`.
  - Added `allow_plan: bool = False` in `_flow.ask`: uses `PLAN_REPLY_TOKENS` only when `allow_plan and _client.plan_capable(kind)`, and on `stop_reason == "max_tokens"` raises `CoachError("The coach ran out of room. Ask for one week.")` without retrying or saving anything.
- **Version bump (`pyproject.toml`, `cyclotron/platform/api.py`, commit `88faada`):** bumped `2.2.3` → `2.2.4`.

## 3. Tests added (commit `a71e54d`, fake client only; no real call)
- `cyclotron/coach/tests/test_plan_slice3.py` (245 lines): two-week plan conversion & `store_plan_card` with app-written `base_change_id` and superseding, `typical_week` without rides & mid-week Monday start, `max_tokens` cut-off on plan-capable call (no retry, nothing saved, plain message), seeded `plan_part` (including `bands.above_s > 0` and `bands = None` -> `None`, and not attached to `activity_package`/`general_package`), and `6000` vs `3000` reply allowance.
- `cyclotron/coach/tests/test_plan_slice3_refusals.py` (138 lines): every refusal — missing basis, ride id not in package, no figure cited, unknown figure path, `typical_week` with a ride, third week, change date outside window / listed weeks, window past `calendar.window`, invalid workouts (non-ERG <3 min and unknown intent, nothing stored), protected sessions (unlisted athlete-placed, past, matched), stale and other-athlete session ids.
- `cyclotron/coach/tests/test_methods_text.py` (115 lines): updated `house.md` word budget for slice 3 (+150 cap over 630) and checked `"Each week has a basis"` in `system("note")`.

## 4. Commits on `gemini/m3-slice3`
1. `cae8be4` — `Add typed coach plan model and proposal builder in _plan.py`
2. `082509c` — `Add plan validation checks, store_plan_card, and supersede_open exclude_id`
3. `686c977` — `Add plan_part package builder and plan shape rules in house.md`
4. `1a7d615` — `Add 6000-token reply allowance and max_tokens cut-off message for plan calls`
5. `a71e54d` — `Add fake-client tests for M3 slice 3 plan model, checks, plan_part and reply tokens`
6. `88faada` — `Bump version to 2.2.4 for Milestone 3 slice 3`
7. *(this commit)* — `Add m3-slice3 report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from the repo root:
- `ruff format .`: `312 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 264 files, 975 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `400 passed, 1 warning in 115.32s (0:01:55)`
- **Files above 280 lines (touched/added in this slice):** none (largest touched/added file is `test_plan_slice3.py` at 245 lines, `_package.py` at 211, `_store.py` at 203, `_flow.py` at 180, `_client.py` at 175, `_plan.py` at 157, `test_plan_slice3_refusals.py` at 138, `_plan_checks.py` at 118, `test_methods_text.py` at 115, `_plan_part.py` at 82, `house.md` at 49).
- **App startup & page smoke check:** no page changed; started `uvicorn cyclotron.web.api:create_app --factory --port 8753` against an empty temp `CYCLOTRON_DATA_DIR`, signed up and onboarded a test athlete, and verified `/calendar` (HTTP 200), `/coach` (HTTP 200), and `/settings` (HTTP 200, version `2.2.4` displayed).

## 6. Differences from task file & what could not be checked
- **Differences:** `docs/reviews/plan-sources-16-dec.md` was not present in the repo (JP confirmed proceeding without it); `_store.supersede_open` gained optional `exclude_id: int | None = None` (agreed with JP) so `store_plan_card` can store the new card first and then supersede older open plan cards; followed `task-m3-slice3.md` and `calendar.Plan` on `remove` (`session_id` only, with own-session reasons in `own_sessions`).
- **Could not check:** No real Anthropic API key or live coach call was used (all coach tests use the fake client), and `plan_part` / plan checks are not wired into live coach calls yet (slice 5), so live model adherence to the `house.md` plan shape and real token usage are unchecked here.
