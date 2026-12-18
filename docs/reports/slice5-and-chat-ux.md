# Report: Slice 5 discipline modules, ongoing constraints, and button-choice replies (`v2.7.0`)

Date: 18 Dec 2026
Branch: `gemini/slice5-and-chat-ux` (from `claude/project-thread-rtr81y` at `d0410cb`)

## What was done
1. **Slice 5 discipline modules (`cyclotron/coach/knowledge/` & `_knowledge.py`):**
   - Added `race.md`, `brevet.md`, and `multi_day.md` matching `gran_fondo.md` and `docs/d2/coaching-architecture.md` / `training-blocks-and-library.md`, citing only curated archetypes in `cyclotron/calendar/_archetypes.py`.
   - Registered all three in `_knowledge.ALL_MODULES` and `_knowledge.DISCIPLINE_MODULES`, preserving clean discipline switching when Main Goal changes and keeping non-event/metric/maintenance/flag calls unloaded.
2. **Ongoing-constraint `coach_profile` update cards (`_chat.py`, `core.md`):**
   - Instructed the coach in `core.md` to propose a `coach_profile` card updating `preferences.notes` when the athlete shares a major ongoing constraint or recurring schedule (e.g., multi-week treatment cycles) so separate threads see it automatically.
   - Updated `_chat._apply()` for `kind == "coach_profile"` to preserve the athlete's stored `preferences.intensity_mix` if omitted on a notes-only update; `source="coach"` continues not to advance `profile_start`, keeping the active conversation live.
3. **Button-choice replies for coach planning questions (`_schema.py`, `_checks.py`, `_chat.py`, `planning_core.md`, `_plan_card.py`, `coach.html`, `_thread.html`, `base.html`, `coach_questions.js`, `style.css`):**
   - Added optional `Reply.question_choices` aligned by index with `Reply.questions` (validated in `_checks.reply()` for count and voice rules), stored on coach chat messages, and requested for bounded planning questions in `planning_core.md`.
   - Rendered unanswered planning questions in Coach chat as interactive choice buttons (`data-q-choice`) plus `Other…` (`data-q-other`) or an open-ended single-line input (`data-q-open`), plus a collapsed optional note box, submitting composed `1. ...` answers via `POST /coach`. Once answered, earlier bubbles show `<ol class="bubble-questions">` and the reply form reverts to the standard box.

## Checks run
- `ruff format --check .` — passed
- `ruff check .` — passed
- `lint-imports` — 6 kept, 0 broken
- `pytest -q` — 508 passed (including `tests/test_slice5_and_chat_ux.py`)
- Browser click-through (local preview server at `127.0.0.1:8765`, desktop `1280x800` and phone `390x844`): verified button toggles, `Other…` text input, empty-submission validation without disabling buttons, zero console errors, zero horizontal overflow, and full `POST /coach` submission + redirect.
