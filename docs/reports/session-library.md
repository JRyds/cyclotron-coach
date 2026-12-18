# Build report: Curated Session & Progression Library — Slice 3 (`gemini/session-library`, v2.5.2)

## What was built
1. **15 curated parametric cycling session archetypes (`cyclotron/calendar/_archetypes.py`, exported via `calendar/api.py`):**
   - Implements all 15 archetypes from `docs/d2/training-blocks-and-library.md` §2 (`recovery_spin`, `endurance`, `endurance_long`, `durability_late_tempo`, `tempo_blocks`, `sweet_spot`, `threshold_cruise`, `over_unders`, `vo2_long`, `vo2_4x8`, `vo2_short_30_15`, `race_surges`, `climb_pacing`, `taper_openers`, `field_test`) with L1–L4 progression ladders, ERG vs. non-ERG (≥ 180 s) variants, and time-cap fitting.
   - `vo2_short_30_15` is ERG-only: omitted from `archetype_menu(erg_on=False)` and rejected by `build_archetype(..., erg_on=False)`.
2. **Plan integration (`cyclotron/coach/_plan_part.py`, `_plan_checks.py`, `knowledge/planning_core.md`):**
   - `plan_part()` exposes the compact ERG-filtered `plan.archetypes` menu.
   - `_plan_checks.check_plan()` deterministically compiles `{"archetype", "level", "minutes", "name", "notes"}` specs into validated `<workout>` dicts before `CoachPlan` and `calendar.preview()`, while keeping free-form `<workout>` JSON as a fallback.
3. **Tests (`cyclotron/calendar/tests/test_archetypes.py`, `cyclotron/coach/tests/test_archetype_plans.py`):**
   - Verifies all 15 archetypes × 4 levels pass `calendar.check_workout()` for ERG on/off, ERG-only gating, single-step ≤ 30 min recovery spin, and end-to-end compilation & acceptance onto the Calendar.

## Checks run
- `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q` (all tests green, including ≤ 300-line file-size limits and version `2.5.2`).
- Independent read-only Gemini review pass.

## Open / next
- Next: **Slice 4 — Training Block Roadmap + `planning_core` + `gran_fondo`** (with a real "Plan ahead" check on JP's data, ~$0.30, and whole-piece review).
