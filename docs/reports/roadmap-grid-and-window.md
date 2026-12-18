# Build report: Visual roadmap grid + Fri–Sun planning window (`v2.6.4`)

Branch: `gemini/roadmap-grid-and-window` (from `origin/claude/project-thread-rtr81y`, `v2.6.3`)

## What was done
1. **CT-styled month-by-week roadmap grid (`cyclotron/web/_roadmap_view.py`, `cyclotron/web/templates/_roadmap_grid.html`, `cyclotron/web/static/roadmap.js`, `cyclotron/web/static/style.css`):**
   - Replaced the bullet list on Coach `roadmap` cards and added the same visual grid inside the **Current training phase** card on **Progress**.
   - Plain month labels (`Dec`, `Jan`, `Feb`, `Mar`, `Apr`) on the left, prominent left-aligned week dates (`14 Dec`), Tron: Ares zone colour bars with glow (`--z1`/`--z2`/`--z3`/`--z4`/`--z5`/`--pz4`), load direction arrows (`↗` / `→` / `↘`), and current-week highlight (`.is-now`).
   - Floating pop-out tooltip (`.rm-popout`) on hover/focus (and tap on phone, dismissed on tap-away or `Escape`) showing week block, load direction, focus, and key session chips without taking permanent vertical space.
   - Deduplicated the roadmap header date when `goal_label` already includes the target date.
2. **Fri–Sun two-week planning window (`cyclotron/calendar/_accept_plan.py`, `cyclotron/coach/_plan_checks.py`, `cyclotron/coach/_roadmap.py`, `cyclotron/coach/knowledge/planning_core.md`):**
   - `calendar.window(today)` now covers today → next Sunday on Mon–Thu (11–14 days, 2 ISO weeks) and today → the Sunday two weeks out on Fri–Sun (15–17 days, 2 full upcoming Mon–Sun weeks).
   - `_plan_checks.check_plan()` allows up to 3 ISO weeks when the window starts on Fri–Sun, and `_roadmap.for_plan()` includes `week_after_next` on Fri–Sun.
3. **Tests & version bump:**
   - Updated `cyclotron/calendar/tests/test_accept_checks.py` and expanded `tests/test_plan_ux_polish.py` (month grid, pop-out attributes, Progress grid, header date deduplication, Fri–Sun `week_after_next`).
   - Bumped version to `2.6.4` in `pyproject.toml` and `cyclotron/platform/api.py`.

## Checks run
- `ruff format --check .` — passed
- `ruff check .` — passed
- `lint-imports` — 6/6 contracts kept
- `pytest -q` — full suite passed
- Desktop (`1280×800`) and phone (`390×844`) click-through on isolated local server — all checks passed (switched `.rm-popout` to opaque `var(--bg)` after visual check)
- Independent read-only Gemini review pass — caught multi-grid tooltip pin isolation, `aria-describedby` tooltip linkage, word-boundary header date deduplication, parsed-week count, and Fri–Sun `check_plan()` test coverage; all fixed and re-tested.

## Open items
- Slice 5a–5c remaining discipline modules (`race`, `brevet`, `multi_day`).
