# Report: Milestone 3, slice 6 — the Plan ahead button on the Calendar (`gemini/m3-slice6`, v2.3.1)

Built by Gemini on branch `gemini/m3-slice6` from `origin/claude/project-thread-rtr81y` (`7e8abe8`, v2.3.0), following `docs/gemini/task-m3-slice6.md` and `docs/drafts/m3-coach-month.md`. Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged. **No Anthropic API key was used and no real coach call was made**; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-m3-slice6.md` — working rules and slice 6 spec (sections A–D, 5 test areas, v2.3.1, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 12 (slice 5) ticked, queue item 13, live state.
3. `docs/drafts/m3-coach-month.md`, `docs/reports/m3-slice1.md` to `m3-slice5.md` — M3 source of truth (including Q1 = Plan ahead button on Calendar) and slice 1–5 build reports.
4. `cyclotron/coach/api.py`, `_chat.py`, `_view.py`, `_store.py` — `chat()` (kind `plan`, no input-level limit), `chats()`, `thread()`, `new_thread()`, `thread_row()`.
5. `cyclotron/web/_coach_chat.py`, `web/templates/coach.html`, `calendar.html`, `web/_calendar.py`, `_calendar_view.py`, `web/static/style.css` — Calendar top bar (`.cal-bar`), Coach chat routes and template.
6. v1 final (`CycloTron` `origin/main`, v1.1.1): `app/templates/calendar.html` and `app/static/style.css` — `.cal-bar`, `a.button-link`, `.segmented` layout and button placement.
7. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py` — 6 architecture contracts, version parity test, and PR rules check.

## 2. What was built (sections A to D)
- **A. Plan thread helper and chat titles (`cyclotron/coach/_chat.py`, 140 lines; `_view.py`, 133 lines; `api.py`, 45 lines; commit `d567702`):**
  - Added `coach.new_plan_thread(athlete_id)` as a thin wrapper over `_store.new_thread(athlete_id, "plan")` and exported it from `cyclotron/coach/api.py` (`coach` remains the only module touching its tables).
  - Updated `coach.chats(athlete_id)` to return a display `title`: `"Plan ahead: <first words>"` for `plan` threads with messages, `"Plan ahead"` for a newly opened empty `plan` thread, and the first message text for `general` threads.
- **A. Calendar button and route (`cyclotron/web/_calendar.py`, 239 lines; `web/templates/calendar.html`, 153 lines; `web/static/style.css`, 1,319 lines; commit `87a4e9d`):**
  - Added `POST /calendar/plan-ahead` (CSRF-protected via router dependency): calls `coach.new_plan_thread(me["id"])` with no coach call and redirects (303) to `/coach?thread=<id>`.
  - Added one `"Plan ahead"` form button (`class="secondary"`) in `.cal-bar` next to `Workouts` and `Week | Month` (matching v1 and M2 button style via `.cal-bar form { display: inline-flex; margin: 0; }` and `.cal-bar button { margin-top: 0; }`).
- **B–D. Planning chat UI (`cyclotron/web/templates/coach.html`, 36 lines; commit `007ba7c`):**
  - For `thread.kind == 'plan'`, renders heading `"Plan ahead"`, an empty textarea (no pre-filled prompt; label `"Message"` when empty, `"Reply"` once messages exist), and the help line `"Ask the coach to plan up to the end of next week. Nothing is sent until you press Send."` directly under the box.
  - Conversation list renders `c.title[:120]` so plan threads appear as `"Plan ahead: <first words>"` (or `"Plan ahead"` before first Send).
  - Input-level independence (section C) was already in `_chat.py` (slice 5) and verified here; paused / no-key behaviour (section D) uses the existing plain flash/banner messages with no new text.
- **Version bump (`pyproject.toml`, 19 lines; `cyclotron/platform/api.py`, 44 lines; commit `abd0c46`):** bumped `2.3.0` → `2.3.1`.

## 3. Tests added (commit `149c1c0`, fake client only; no real coach call)
- `tests/test_plan_slice6.py` (283 lines — reported below as >280 lines, under 300-line cap):
  1. `test_plan_ahead_post_creates_thread_without_call_and_isolates_athletes`: `POST /calendar/plan-ahead` creates one empty `plan` thread, makes 0 fake-client calls, redirects to `/coach?thread=<id>`, and another signed-in athlete cannot open it.
  2. `test_plan_thread_shows_heading_and_help_but_general_thread_does_not`: plan thread shows `"Plan ahead"`, empty textarea, and the help line; general thread shows `"Conversation"` and no help line.
  3. `test_plan_thread_at_questions_level_gets_plan_part_unlike_general_chat`: at `input_level = "questions"`, Send in a `plan` thread sends `package["plan"]` with `effort = "high"` and stores a valid plan card; the same text in a `general` chat sends no `"plan"` part.
  4. `test_chats_lists_plan_threads_with_title`: empty plan thread titled `"Plan ahead"`, messaged plan thread titled `"Plan ahead: <first words>"` in both `coach.chats()` and `/coach`, general thread unchanged.
  5. `test_calendar_plan_ahead_button_appears_once_across_months_and_views`: button appears once on current month, past month, future month, and Week view.
  6. `test_plan_ahead_opens_when_no_key_or_paused_and_send_shows_existing_message`: button still opens the chat with no key or `coach_paused` set; Send with no key shows the existing plain message with 0 calls.

## 4. Commits on `gemini/m3-slice6`
1. `d567702` — `Add coach.new_plan_thread and Plan ahead titles in coach.chats`
2. `87a4e9d` — `Add Plan ahead button and POST /calendar/plan-ahead route`
3. `007ba7c` — `Show Plan ahead heading, help line, and chat titles on Coach page`
4. `149c1c0` — `Add tests for M3 slice 6 Plan ahead button, planning chat, and titles`
5. `abd0c46` — `Bump version to 2.3.1 for Milestone 3 slice 6`
6. *(this commit)* — `Add m3-slice6 report and update HANDOFF and TRACKER`

## 5. Checks run (real output)
All run from the repo root:
- `ruff format .`: `322 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 270 files, 1037 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `425 passed, 1 warning in 143.83s (0:02:23)`
- **Files above 280 lines (touched/added):** `tests/test_plan_slice6.py` (283 lines; under the 300-line cap) and pre-existing `cyclotron/web/static/style.css` (1,319 lines). All other touched files are <= 239 lines (`_calendar.py` 239, `calendar.html` 153, `_chat.py` 140, `_view.py` 133, `coach/api.py` 45, `platform/api.py` 44, `coach.html` 36, `pyproject.toml` 19).
- **Browser click-through (laptop 1280×800 and phone 390×844, local app on `http://127.0.0.1:8756`, zero console errors, zero error pages, zero horizontal overflow):**
  - Laptop `/calendar` (December 2026) and next month (`/calendar?view=month&date=2027-01-01`): `"Plan ahead"` button appears once on a single aligned `.cal-bar` row alongside Today, prev/next, heading, Workouts, and Week|Month.
  - Laptop `/coach?thread=1` (via `"Plan ahead"`): `"Plan ahead"` heading, empty textarea, and help line displayed; `/coach` lists `"Plan ahead"` (`0 messages`); `/settings` shows `CycloTron Coach 2.3.1`.
  - Phone `/calendar` and `/coach?thread=1`: `.cal-bar` wraps cleanly with no overlap; planning chat heading, empty box, help line, and Send button stack cleanly with zero horizontal overflow.

## 6. Differences from task file & what could not be checked
- **Differences:** None.
- **Could not check:** No Anthropic API key was used and no real coach call was made; real model plan quality on JP's own rides, look-and-feel judgement of button placement vs v1's Calendar, and wording judgement on `"Plan ahead"` and the help line remain for JP.
