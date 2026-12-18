# Build report: Home & Progress phase display — Slice 4b (`gemini/phase-display`, v2.6.1)

## What was built
1. **Shared phase summary (`cyclotron/web/_home.py` `phase_view`):**
   - Reads `coach.roadmap_summary(athlete_id, today)` (zero AI tokens) and formats the active block, week-in-block, goal countdown, focus, and upcoming phase trail (`Build 1 → Specificity → Taper`). Hidden when no roadmap is active.
2. **Home (`cyclotron/web/templates/home.html`):**
   - Shows a single linked status line under the sync line (e.g. *"Build 1 · Week 2 of 4 · 10 weeks to Mallorca 312"*) linking to `/progress`.
3. **Progress (`cyclotron/web/_progress.py`, `cyclotron/web/templates/progress.html`):**
   - Shows a compact **Current training phase** card above Goals with the active block/week/countdown line, current week focus, and upcoming phase transitions.
4. **Tests (`cyclotron/web/tests/test_progress_page.py`):**
   - Verifies both pages hide the phase UI when no roadmap is active and render the status line, focus, and block trail when active.

## Checks run
- `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q`, laptop & phone browser click-through, and independent read-only review.
