# Build report: Modular coaching knowledge loader — Slice 2 (`gemini/coaching-loader`, v2.5.1)

## What was built
1. **Clean 3-layer split under `cyclotron/coach/knowledge/`** (retired monolith `house.md`, `methods.md`, and unused `onboarding.md` with zero silent rule drops and zero new coaching claims):
   - **Layer 1 (`core.md`):** house JSON/citation/action rules, coach identity, tone, plain-English rules, "use only figures sent", and all hard "Never" rules (dead `onboarding` stage line removed).
   - **Layer 2 (at most one per call):** `ride_note.md` (`check`/`note`/activity `reply`), `planning_core.md` (`plan` and planning `chat`, including `<workout>` schema and worked JSON example), `flag_wording.md` (`flag` calls).
   - **Layer 3 (context add-ons, triggered only when relevant):** `recovery_and_breaks.md`, `tests_and_thresholds.md`, `strength_and_other_sports.md`.
2. **Deterministic 3-layer loader (`cyclotron/coach/_knowledge.py`) & wiring (`_package.py`, `_flow.py`):**
   - `_knowledge.select()` deterministically picks modules from call kind, athlete profile, package, breaks, and conversation messages, keeping loaded modules monotonic within a multi-turn thread so Anthropic prompt caching holds.
   - `_knowledge.render()` emits two cached system blocks (Layer 1 `core` cached across all calls + Layer 2/3 cached across thread turns), using `athletes.V2_SECTIONS` for v2 profiles and `athletes.SECTIONS` for legacy v1 profiles.
   - `_flow.ask()` records the selected `modules` list in saved package metadata so it is inspectable in "What the coach saw".
3. **Tests (`test_knowledge_loader.py`, updated `test_methods_text.py`, `test_coach.py`, `test_plan_workout_wording.py`):**
   - Proves every existing required phrase is preserved with zero source leakage and zero banned words, only triggered modules load per call, multi-turn threads remain monotonic, and per-call prompt size drops significantly vs. the old monolith.

## Checks run
- `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q` (all tests green, including ≤ 300-line file-size limits and version `2.5.1`).
- Independent read-only Gemini review pass.

## Open / next
- Next in updated Option B sequence: **Slice 3 — Curated Session & Progression Library** (`cyclotron/workouts/_archetypes.py`).
