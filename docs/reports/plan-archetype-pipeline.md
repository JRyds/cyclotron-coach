# Build report: Plan archetype pipeline (`v2.6.2`)

Branch: `gemini/plan-archetype-pipeline` (from `origin/claude/project-thread-rtr81y`, `v2.6.1`)

## Root cause
During live Plan ahead testing on `v2.6.1`, `POST /coach` raised a Pydantic `ValidationError` inside `_flow.save_action()` when the coach returned a `plan` card using curated workout archetypes (`{"archetype": "recovery_spin", ...}`).

- `_plan_checks.check_plan()` expanded archetype dicts via `_expand_archetypes()` and returned `(parsed, probs)`,
- `_checks.action()` discarded `parsed` (`_, probs = ...`) instead of normalizing `a.content` (unlike `coach_profile` and `roadmap`),
- `_flow.save_action()` then called `_plan.CoachPlan.model_validate(action.content)` directly on the unexpanded raw dict.
- Slice 3's integration test called `_plan_checks.check_plan()` directly instead of testing the full `api.chat(..., kind="plan") -> _checks.reply() -> save_action() -> api.open_plan() -> api.decide()` flow.

## What was done
1. **Single plan parsing/expansion path (`cyclotron/coach/_plan_checks.py`):**
   - Added `parse_plan(athlete_id, raw_content, today)` which runs `_expand_archetypes()` and `CoachPlan.model_validate()`.
   - Guarded `_expand_archetypes()` so it skips `athletes.settings_on()` when no workout contains `"archetype"`.
   - Routed `check_plan()` through `parse_plan()`.
2. **Normalize validated plan actions (`cyclotron/coach/_checks.py`):**
   - In `action()` for `kind == "plan"`, stored `a.content = parsed.model_dump(mode="json", by_alias=True)` when validation passes, matching `coach_profile` and `roadmap`.
3. **Eliminate duplicate raw `CoachPlan.model_validate` (`cyclotron/coach/_flow.py`):**
   - Routed `save_action()` for `action.kind == "plan"` through `_plan_checks.parse_plan()`, so even a direct caller passing unexpanded archetype specs expands through the same single path.
4. **End-to-end regression tests (`cyclotron/coach/tests/test_archetype_plans.py`):**
   - Added `test_plan_chat_end_to_end_with_archetypes_saves_and_accepts` covering `api.chat(..., kind="plan") -> _checks.reply() -> save_action() -> api.open_plan() -> api.decide()`.
   - Added `test_save_action_expands_unexpanded_archetype_plan_directly`.
5. **Docs & version bump:**
   - Bumped version to `2.6.2` in `pyproject.toml` and `cyclotron/platform/api.py`.
   - Updated `docs/HANDOFF.md` rule 8 (read-only browser inspection of the live server allowed; writes and paid AI calls remain off-limits without JP's go-ahead) and `docs/TRACKER.md`.

## Checks run
- `ruff format --check .` — passed
- `ruff check .` — passed
- `lint-imports` — 6/6 contracts kept
- `pytest -q` — full suite passed
- Independent read-only Gemini review pass — clean

## Open items
- Resume live whole-piece Plan ahead verification on ZimaOS once `v2.6.2` is live.
