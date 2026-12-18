# Build report: Plan & Roadmap UX polish (`v2.6.3`)

Branch: `gemini/plan-ux-polish` (from `origin/claude/project-thread-rtr81y`, `v2.6.2`)

## What was done
1. **Accepting a `plan` card redirects to Calendar (`cyclotron/web/_activity.py`):**
   - `POST /cards/{action_id}` now redirects to `/calendar` after accepting a `plan` card (with the `"Plan accepted: N sessions added."` flash), so the athlete immediately sees the scheduled rides.
2. **Roadmap card block breakdown before Accept (`cyclotron/web/_plan_card.py`, `cyclotron/web/templates/_cards.html`):**
   - Added `roadmap_view(action)` and wired it into `enrich_card()` to group consecutive roadmap weeks into compact blocks (block label, week count, date range, focus) plus goal summary (`goal_label`, `goal_date`, total weeks).
   - Rendered the breakdown inside roadmap cards before and after Accept.
3. **Accept & plan next 2 weeks button (`cyclotron/web/templates/_cards.html`, `cyclotron/web/_activity.py`):**
   - Open `roadmap` cards now offer **Accept & plan next 2 weeks** (primary button with `data-busy`) alongside **Accept** and **Decline**.
   - Accepting with `follow_up=plan` accepts the roadmap and immediately runs `coach.chat(..., kind="plan")` in the same thread; if the follow-up call fails (e.g. paused), the accepted roadmap is preserved and the error is flashed cleanly.
4. **Empty Plan ahead & Coach starter buttons (`cyclotron/web/_coach_chat.py`, `cyclotron/web/templates/coach.html`):**
   - Added one-click starter buttons (`name="starter"`) alongside the free-text composer on `/coach` and empty `plan` threads.
   - Without an active roadmap: *Build my training roadmap* and *Plan my next two weeks*.
   - With an active roadmap: *Plan my next two weeks* and *Review my roadmap*.
5. **Power zone wording (`cyclotron/coach/knowledge/core.md`):**
   - Added rule to name power zones `"Power Z1"`–`"Power Z6"` (e.g. `"Power Z2"`, not `"Zone 2"`).
6. **Tests & version bump:**
   - Added 6 web integration tests in `tests/test_plan_ux_polish.py` (including guarding `then=plan` / `follow_up=plan` on non-roadmap cards).
   - Bumped version to `2.6.3` in `pyproject.toml` and `cyclotron/platform/api.py`.

## Checks run
- `ruff format --check .` — passed
- `ruff check .` — passed
- `lint-imports` — 6/6 contracts kept
- `pytest -q` — full suite passed
- Desktop (`1280×800`) and phone (`390×844`) click-through on isolated local server — all 4 checks passed
- Independent read-only Gemini review pass — caught missing roadmap-only guard on `follow_up=plan`, single-form `data-busy` button disabling via `name="then"`, and empty `goal_label` separator; all fixed and re-tested.

## Open items
- Optional follow-up later: structured button replies for arbitrary coach questions (requires `Reply` schema change).
