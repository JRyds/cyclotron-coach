# Build report: Training Block Roadmap + `planning_core` + `gran_fondo` — Slice 4 (`gemini/roadmap-and-gran-fondo`, v2.6.0)

## What was built
1. **Stored Training Block Roadmap (`coach_roadmaps` migration + `cyclotron/coach/_roadmap.py`):**
   - Added `0004_roadmaps.sql` creating `coach_roadmaps` (STRICT, scoped to `athlete_id`) and extending `coach_actions.kind` to allow `'roadmap'`.
   - Typed `Roadmap` / `RoadmapWeek` validation (Monday starts, chronological order, `week_in_block <= block_weeks`, valid `calendar.ARCHETYPES` references), `save()` superseding older active roadmaps, `active()` auto-superseding stale roadmaps older than `profile_start`, `clear_all()` for `start_again`, and compact `for_plan()` rendering (~120 tokens) exposed in `plan.roadmap` and `coach.api`.
2. **`roadmap` Accept/Decline card & lifecycle wiring (`_schema.py`, `_checks.py`, `_chat.py`, `_plan_part.py`, `_restart.py`):**
   - Coach can propose a multi-week `roadmap` card; accepting activates it in `coach_roadmaps` and feeds `plan.roadmap` into subsequent 2-week Calendar planning calls.
   - Switching Main Goal in Settings supersedes the active roadmap; **Start again** deletes `coach_roadmaps` rows for that athlete.
3. **Layer 3 `gran_fondo` discipline module & upgraded `planning_core` (`knowledge/gran_fondo.md`, `_knowledge.py`, `knowledge/planning_core.md`):**
   - Added `gran_fondo.md` (long climbs, steady pacing, late-ride durability, long-ride fuelling, 2-week taper, Gran Fondo archetype priorities), loaded automatically only when Main Goal is an event with `event_type == "gran_fondo"` (never on `race`, `brevet`, `multi_day`, Performance targets, or `Maintenance`).
   - Upgraded `planning_core.md` to use the two-tier model (`plan.roadmap` + `plan.archetypes` + v2 profile daily time caps, away dates, and leg-tiring sessions).
4. **Tests (`test_roadmap_and_gran_fondo.py`, updated `test_methods_text.py`):**
   - Covers roadmap validation, `roadmap` card accept → `plan.roadmap` → goal-switch supersede, Start again cleanup, `gran_fondo` trigger isolation, and source-leakage / banned-word guards across all modules.

## Checks run
- `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q` (all tests green, including ≤ 300-line file-size limits and version `2.6.0`).
- Independent read-only Gemini review pass.

## Open / next
- Whole-piece review with JP (including a real "Plan ahead" verification on JP's data, ~$0.30, after JP's explicit go-ahead), followed by **Slice 4b — Home & Progress phase display**.
