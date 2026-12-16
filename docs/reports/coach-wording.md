# Report: Coach wording (`gemini/coach-wording`, v2.2.1)

Built by Gemini on branch `gemini/coach-wording` from `origin/claude/project-thread-rtr81y` (`18b8007`, v2.2.0), following `docs/gemini/task-coach-wording.md` and `docs/reviews/coaching-wording-16-dec.md` (Option A: all seven approved pieces added to `methods.md` and `docs/d2/coaching-methods.md`, no code change to `system()` or `house.md`). Draft PR opened into `claude/project-thread-rtr81y` for Claude's review; nothing merged.

## 1. Files read
1. `docs/gemini/rules.md` and `docs/gemini/task-coach-wording.md` — working rules and task brief (7 wording edits, Option A, SSR sections 11 & 18, tests, version 2.2.1, handover).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` — roles, branch rules, queue item 7, live state of drafts/reports/branches.
3. `docs/reviews/coaching-wording-16-dec.md` and `docs/reviews/coaching-proposals-16-dec.md` — approved exact wording (verified identical to `task-coach-wording.md`), SOURCE lines, and source-reading caveats.
4. `cyclotron/coach/methods.md`, `cyclotron/coach/house.md` (lines 35–45), and `cyclotron/coach/_package.py` (`system()`, lines 24–32) — current methods text, existing `break` action, and cached system prompt builder.
5. `docs/d2/coaching-methods.md` and `cyclotron/coach/tests/test_coach.py` (239 lines; `test_methods_text_is_d2s` at line 213).
6. `docs/d2/sports-science-reference.md` (sections 11 and 18).
7. `.github/pull_request_template.md`, `tools/pr_check.py`, `pyproject.toml`, and `cyclotron/platform/api.py`.

## 2. Edits completed (with landed line numbers)
Every wording edit was applied identically to `cyclotron/coach/methods.md` (145 lines) and `docs/d2/coaching-methods.md` (151 lines), commit `81b9a26`:

1. **Edit 1 — "Looking ahead" (after-ride note):** done — landed on `methods.md` L67 (`docs/d2/coaching-methods.md` L73). Appended the two-session Above threshold guide sentence.
2. **Edit 2 — Strength (More coaching knowledge):** done — landed on `methods.md` L119 (`docs/d2/coaching-methods.md` L125), after the 15-weeks endurance bullet.
3. **Edit 3 — Event rehearsal (Reading the activity):** done — landed on `methods.md` L37 (`docs/d2/coaching-methods.md` L43), at the end of "Reading the activity".
4. **Edit 4 — Staying tired (Load and recovery):** done — landed on `methods.md` L88 (`docs/d2/coaching-methods.md` L94), after "Morning readings"; deleted the old standalone `- Overreached athletes often adapt less: ...` bullet from "More coaching knowledge". Uses the existing `break` action in `house.md` L39–41; `house.md` untouched.
5. **Edit 5 — Week shape and Above threshold sessions (Planning):** done — landed on `methods.md` L130–131 (`docs/d2/coaching-methods.md` L136–137), after "Raise load gradually...".
6. **Edit 6 — Strength days (Planning):** done — landed on `methods.md` L132 (`docs/d2/coaching-methods.md` L138), directly after Edit 5. Kept the approved wording `"next to hard rides"` as written (not the band name).
7. **Edit 7 — Events and pacing (Planning):** done — landed on `methods.md` L125–126 (`docs/d2/coaching-methods.md` L131–132), directly after "Build the season back from the goal...".

**Reference updates (`docs/d2/sports-science-reference.md`, commit `3a14c2b`):**
- **Section 11 (Planning table):** added 4 rows (`Sessions with Above threshold work`, `Week shape`, `Strength days`, `Events and pacing`) with SOURCE facts from P1–P3 word for word, keeping all `CHAPTER TITLES ONLY` and `ABSTRACT ONLY` marks.
- **Section 18 (Coaching knowledge table):** updated the existing `Bellinger 2020` row's "How it uses it" to note the line now sits inside the "Staying tired" bullet (row kept), and added 4 rows (two sessions with Above threshold work, heavy strength work beside riding with Berryman 2018 `ABSTRACT ONLY` and Rønnestad and Mujika 2013 `SUMMARY ONLY` marked unused, event rehearsal, and Staying tired with Meeusen 2013 `ABSTRACT ONLY`, Walsh 2021, and the rest-until-own-range app rule).

**Version bump (`4775ad6`):** bumped `2.2.0` → `2.2.1` in `pyproject.toml` and `cyclotron/platform/api.py`.

## 3. Word and token counts (`cyclotron/coach/methods.md`)
Measured with Python `.split()` against `origin/claude/project-thread-rtr81y:cyclotron/coach/methods.md`, using the brief's `words × 1.4` estimate:
- **Before:** 2,969 words (2,968 in `coaching-wording-16-dec.md` + 1 word `15,` added in v2.2.0 durability step).
- **Added text:** 566 words → **~792 tokens**.
- **Removed line:** 20 words → **~28 tokens**.
- **Net change:** +546 words → **~764 net tokens** (under the 900-token ceiling; matches the 764-token budget exactly).
- **After:** 3,515 words (145 lines).

## 4. Tests added (`cyclotron/coach/tests/test_methods_text.py`, 97 lines, commit `8f0a729`)
`cyclotron/coach/tests/test_coach.py` was already 239 lines, so the new tests were placed in `cyclotron/coach/tests/test_methods_text.py` (keeping `test_methods_text_is_d2s` unchanged in `test_coach.py`):
1. `test_seven_new_pieces_appear_once_each` — checks all 7 unique phrases plus `"about two sessions a week with Above threshold work at most"` appear once each.
2. `test_deleted_overreached_bullet_is_replaced_inside_staying_tired` — checks the old standalone bullet is gone and `"Overreached athletes often adapt less"` appears once inside `**Staying tired.**`.
3. `test_methods_contains_no_sources_or_comments` — guards against `<!--`, `http`, `doi`, and study names (`Llanos`, `Meeusen`, `Walsh`, `Stöggl`, `Abbiss`, `Vieira`, `Jones`).
4. `test_new_pieces_avoid_age_and_unapproved_hard` — checks none of the new lines contain whole-word `age` or `hard` (allowing only the approved `"next to hard rides"` in Edit 6).
5. `test_methods_word_count_within_token_budget` — guards `len(words) <= OLD_METHODS_WORDS + 600` (`OLD_METHODS_WORDS = 2968` from `coaching-wording-16-dec.md`).
6. `test_system_note_includes_staying_tired_and_break_action` — checks `_package.system("note")` includes `"Staying tired"` and the `break` action from `house.md`.

## 5. Commits on `gemini/coach-wording`
1. `81b9a26` — `Add seven approved coach wording rules to methods.md and D2`
2. `3a14c2b` — `Document coach wording sources in sports-science-reference.md`
3. `8f0a729` — `Add tests for coach wording rules, source guards and token budget`
4. `4775ad6` — `Bump version to 2.2.1 for coach-wording text release`
5. *(this commit)* — `Add coach-wording report and update HANDOFF and TRACKER`

## 6. Checks run (real output)
All run from the repo root:
- `ruff format --check .`: `291 files already formatted`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 256 files, 900 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `374 passed, 1 warning in 108.51s (0:01:48)`
- **Files above 280 lines (none touched here; all Python/test/tool files <= 300):** `cyclotron/science/_ride_parts.py` (298), `cyclotron/web/_workout_form.py` (295), `cyclotron/science/_sections.py` (294), `cyclotron/web/static/ride.js` (289), `cyclotron/web/tests/test_calendar_plan.py` (289), `cyclotron/web/tests/test_activity_extras.py` (285), `tools/traceability.py` (282), plus static CSS `cyclotron/web/static/style.css` (1300) and `leaflet.css` (661). Modified files: `cyclotron/coach/methods.md` (145), `cyclotron/coach/tests/test_methods_text.py` (97), `cyclotron/platform/api.py` (44).
- **Page click-through:** no page changed.

## 7. Differences from task file & what could not be checked
- **Differences:** None. Two minor notes recorded: (1) `methods.md` started at 2,969 words rather than 2,968 (one word from v2.2.0's `15,` durability step), while the net change is exactly +546 words (~764 tokens); (2) Edit 6 keeps the approved phrase `"next to hard rides"` as instructed.
- **Could not check:** A real Anthropic coach call with the updated `methods.md` was not run (no live API key), so how the real coach applies the new rules in tone, frequency of strength suggestions, and timing of the `break` action card can only be judged by JP on real notes and planned weeks.
