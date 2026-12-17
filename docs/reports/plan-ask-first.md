# Build report: ask first, then plan (`plan-ask-first`, v2.4.1)

Built by Gemini on 17 Dec 2026 on branch `gemini/plan-ask-first` (from `origin/claude/project-thread-rtr81y`, `9655ec3`). Draft PR into `claude/project-thread-rtr81y`; not merged.

## Files read (Step 0)
1. `docs/gemini/rules.md` — working rules, v1 layout parity, 300/150-line caps, branch/PR/click-through checks.
2. `docs/gemini/task-plan-ask-first.md` — task spec for v2.4.1 (Parts A–D, tests, checks, report, PR).
3. `docs/HANDOFF.md` — roles, milestones, branch/commit rules, queue item 16, recent handoffs.
4. `docs/TRACKER.md` — state of all drafts, reports, queue items, and branches.
5. `docs/gemini/task-plan-fixes.md` — previous v2.4.0 spec for context on voice/plan/saw checks.
6. `cyclotron/coach/house.md` — coach house rules sent in every call.
7. `cyclotron/coach/methods.md` — coaching methods sent in every call.
8. `docs/d2/coaching-methods.md` — D2 copy of `methods.md`.
9. `cyclotron/coach/tests/test_methods_text.py` — wording, source-leak, D2 parity, and word-cap tests.
10. `cyclotron/coach/_schema.py` — Pydantic output schemas (`Action`, `Section`, `Note`, `Question`, `Check`, `Reply`) and `MAX_QUESTIONS = 8`.
11. `cyclotron/coach/_checks.py` — reply/note/check/action validation and voice checks.
12. `cyclotron/coach/_flow.py` — `ask()` retry loop (`TRIES = 2`), refusal logging, and activity flows.
13. `cyclotron/coach/_chat.py` — Coach chat (`_talk`, `new_plan_thread`, `chat`, `onboarding`) and card decisions.
14. `cyclotron/coach/_store.py` — SQLite helpers for threads, messages, packages, actions, and `coach_calls`.
15. `cyclotron/coach/_view.py` — read models for threads, chat list, open plan card, Home "For you", and `what_the_coach_saw`.
16. `cyclotron/coach/_plan_checks.py` — plan validation (window, weeks, basis, figures, voice, caps) and `store_plan_card`.
17. `cyclotron/coach/_plan_part.py` — `plan` package section (`ride_minutes_by_week`, `max_week_ride_minutes`, `above_threshold_rides_by_week`, `ftp_check`).
18. `cyclotron/calendar/_check_steps.py` — `Step`/`Repeat`/`Workout` models and `athlete_problems`.
19. `cyclotron/calendar/tests/test_workouts.py` — workout, target, repeat, and non-ERG rule tests.
20. `cyclotron/web/templates/_thread.html` — thread and chat bubble rendering.
21. `cyclotron/web/templates/_cards.html` — action cards and "What the coach saw" link.
22. `cyclotron/web/templates/saw.html` — "What the coach saw" calls/tokens table and package sections.
23. `cyclotron/web/static/style.css` — `.bubble`, `.bubble-text`, and `.bubble-cards` styles.
24. `cyclotron/web/_coach_chat.py` — `/coach` GET/POST routes.
25. `tests/test_version.py` — version parity between `pyproject.toml` and `cyclotron/platform/api.py`.
26. `.github/pull_request_template.md` — PR checklist template.
27. `tools/pr_check.py` — CI PR rules validator.

## What was built

### Part A — Ask first, in code
- `cyclotron/coach/_schema.py` (80 lines): added `Reply.questions: list[Annotated[str, Field(min_length=1, max_length=300)]]` with default `[]`, `max_length=MAX_QUESTIONS`, and the planning-only description.
- `cyclotron/coach/_checks.py` (251 lines): added `call_kind: str | None = None` to `reply()`. When `r.questions` is non-empty:
  - refuses unless the call is a chat (Plan ahead or Coach chat) whose package has a `plan` part, with `"Questions belong only in a chat with a `plan` part."` (changed in review: Coach chat at the suggestions level also carries the plan part);
  - refuses when `r.action is not None` with `"Ask your questions first, or send the plan, not both."`;
  - runs `voice_problems(f"question {idx}", q, known)` on every question.
  Uses the existing `TRIES = 2` refusal/retry path in `_flow.ask()` with no new loop or retry.
- `cyclotron/coach/_chat.py` (140 lines) & `cyclotron/coach/_flow.py` (242 lines): passed `call_kind` into `_checks.reply`; stored `"questions": reply.questions` in the coach chat message `body` next to `figures` and `choices` (so `_package.conversation()` also sends them back on the next turn).
- `cyclotron/web/templates/_thread.html` (35 lines) & `cyclotron/web/static/style.css`: rendered `m.body.questions` inside the same coach `.bubble` as `<ol class="bubble-questions">` below `.bubble-text`, with a minimal list margin (`margin: var(--space-2) 0 0; padding-left: 1.4rem;`).

### Part B — Coach wording
- `cyclotron/coach/methods.md` (156 lines) & `docs/d2/coaching-methods.md` (exact copy after `---`):
  - Replaced the Strength bullet in Planning with: `"Strength: ask which days they lift and how the legs feel before you plan, as above, and plan rides around the answer."`
  - Added the `"Ask before you plan..."` bullet at the end of Planning.
  - Added the `"Write a chat or plan reply as three or four short paragraphs..."` bullet at the end of How you write.
- `cyclotron/coach/house.md` (70 lines): added `"With a `plan` part, send \`questions\` and no \`action\`, or send the \`action\` and no \`questions\`; never both."` to the `chat` stage line.
- `cyclotron/coach/tests/test_methods_text.py` (168 lines): added required/removed phrase checks and named baseline constants (`PLAN_FIXES_METHODS_WORDS = 3668`, `PLAN_FIXES_HOUSE_WORDS = 1105`, `MAX_PLAN_ASK_FIRST_TOTAL_WORDS = 150`).

### Part C — 3-minute rule for steps measured by distance or calories
- `cyclotron/calendar/_check_steps.py` (207 lines): extended `athlete_problems(workout, erg_on)` so that when `erg_on` is false, every step with `duration_kind in ("distance", "calories")` (standalone or inside a repeat, with or without a target) is refused with: `"Without ERG every step must last at least 3 minutes. Use time steps of 3 minutes or more, not distance or calories."` With ERG on, both remain allowed; `lap_press`, `hr_*`, and `power_*` remain unchanged. Because `calendar.validate`, `calendar.check_workout`, `calendar.save_workout`, `calendar.preview`, `calendar.accept`, and the web workout builder (`web/_workout_form.py` / `web/_workouts.py`) all call `athlete_problems`, both coach plans and the athlete's own workout builder enforce this rule from one place.
- `cyclotron/coach/house.md`: added `"; distance and calorie steps are refused without ERG"` to the `<workout>` non-ERG line.
- Places changed for Part C: `cyclotron/calendar/_check_steps.py`, `cyclotron/coach/house.md`, `cyclotron/coach/tests/test_methods_text.py`, `cyclotron/calendar/tests/test_workouts.py`, `cyclotron/web/tests/test_plan_ask_first_ui.py`.

### Part D — Checks and proposal

#### D1. What the coach saw and double-refusal visibility
- Verified that a request retried after a refusal lists both tries in "What the coach saw" with a `Refused` tag chip on the first and the combined token/cost total in the `Total` row; added a web E2E test (`tests/test_plan_ask_first_e2e.py`) asserting the rendered `/saw/<id>` HTML.
- **When both tries are refused and nothing is saved:** both calls are inserted into `coach_calls` (`refused = 1`, `package_id = NULL`), and the event log records the two `"Coach <kind> reply refused (try 1/2): ..."` warning lines (reasons only). However, no `coach_packages` row is saved, so there is no "What the coach saw" link, and `coach_calls` is not displayed on any other page — meaning the token cost of a double-refused request was invisible in the UI.
- **Small change added:** `cyclotron/coach/_store.py` (`calls_by_ids`, 261 lines) and `cyclotron/coach/_flow.py` (242 lines) now log one event log warning line on double refusal with the call kind and token total: `"Coach <kind> call failed after 2 tries: <total> tokens (<in> in, <cache_read> cache read, <cache_write> cache write, <out> out)"`, tested in `cyclotron/coach/tests/test_saw_calls_and_log.py`.

#### D2. VO2 rep and easy-ride targets (proposal only — no wording or numbers changed)
- **Where the numbers come from:**
  - `cyclotron/coach/house.md` line 44 specifies `target: {"kind": "power_pct_ftp", "low_pct", "high_pct"}` (30–300% of FTP, never watts).
  - `cyclotron/coach/house.md` lines 54–59 (the worked example `3x4 min Threshold`) uses 55–65% FTP for warm-up, 95–100% for active threshold reps, and 50–60% for recovery and cool-down.
  - `cyclotron/coach/methods.md` line 46 (Reading a ride → Efforts) gives the example `"five sustained 4-minute efforts at 110% of FTP, the last two fading"` and classifies hard efforts (`threshold`, `VO2 max`, `anaerobic`) by average % of FTP.
  - `cyclotron/coach/methods.md` Planning gives no explicit % FTP bands for easy rides or VO2 reps (only `"Easy rides of 30 minutes or less are one step with one target"` and the `plan.ftp_check.on` Low-aerobic-only rule), so the model falls back on standard Coggan Power Z5 (106–120% FTP) for VO2 reps and ~50–65% FTP for easy rides.
  - `cyclotron/coach/_plan_part.py` sends `rides` (intent, minutes, TSS/TRIMP, RPE) and `ftp_check` (`on`, `ftp`, `from_rides`), not recent best power for 5/8/20 minutes (`general_package["profile"]["records"]` includes 5 min and 20 min but not 8 min, and `plan` does not surface or anchor targets to them).
- **What 110–120% (and 55–65%) means at FTP 80 W:**
  - 110–120% of 80 W = **88–96 W** (only an 8 W target window, and 6–16% above a best recent 17-minute ride of ~83 W without recent 5-minute proof that 88–96 W is repeatable for 3–5 min reps).
  - 55–65% of 80 W = **44–52 W** (an 8 W window at very low absolute watts, where non-ERG trainer/cadence variance easily spans ±5–10 W; full Power Z2 56–75% is 45–60 W).
- **Options:**
  1. **Option 1 (Plan-part data + prompt rule, no hard cap):** Add `best_recent_power_w` for 5, 8, and 20 minutes (last 6 weeks) to `plan_part` and add a Planning rule in `methods.md`: anchor Above-threshold rep targets to what the athlete has recently held for 5–8 minutes (do not prescribe non-test rep targets above recent 5-minute power), and keep easy-ride targets at a practical band (e.g. 55–70% FTP, or HR/open when FTP is low).
  2. **Option 2 (Option 1 + hard code check in `_plan_checks.py`):** Also refuse any non-test step whose `high_pct * ftp / 100` exceeds recent 5-minute best power (or `1.05 * best_5min_w`) when a 6-week 5-minute best exists.
- **Recommendation:** **Option 1 first, then Option 2 only if a real call still overshoots.** Training-only 6-week 5-minute bests can understate true 5-minute capacity after an easy base block (`methods.md` line 48 already notes *"Training-only best efforts often fall short of a test"*), so a hard cap at 100% of a training-only best could cause false refusals during progression. Giving the coach the 5/8/20-minute figures directly in `plan` with clear guidance solves the missing context cleanly; a hard cap can be added later if needed.

#### D3. Paragraph display
- Confirmed visually in the browser on `/coach?thread=2` at both laptop (`1280x800`) and phone (`390x844`) widths: `.bubble-text` (`white-space: pre-wrap`) renders blank-line-separated paragraphs as distinct paragraphs with clear spacing and no overflow. No CSS/markup change needed.

## Words and tokens added per call
- `cyclotron/coach/methods.md`: 3668 → 3791 words (**+123 words**).
- `cyclotron/coach/house.md`: 1105 → 1131 words (**+26 words**: +18 in Part B, +8 in Part C).
- **Combined total:** **+149 words** (within the 150-word cap; roughly **+200 tokens** per cached system prompt, paid once per cache write).

## Tests added
- `cyclotron/coach/tests/test_plan_ask_first.py` (6 tests): `Reply.questions` schema limits, questions-only reply accepted & stored, questions + plan action refused twice with exact 2 calls and `CoachError` (nothing saved), two-turn questions → answer → plan card order, `questions` refused in general chat & activity reply, voice check on `questions`.
- `cyclotron/coach/tests/test_methods_text.py`: updated for new phrases, removed old Strength bullet, non-ERG distance/calorie clause, and +150 combined word cap.
- `cyclotron/calendar/tests/test_workouts.py`: distance & calorie steps refused without ERG (standalone, with target, inside repeats), accepted with ERG; `lap_press`/`hr_below`/`power_above` still allowed without ERG.
- `cyclotron/coach/tests/test_saw_calls_and_log.py`: double refusal logs call kind and token total.
- `cyclotron/web/tests/test_plan_ask_first_ui.py`: workout builder refuses distance step without ERG (422 with new message) and accepts with ERG on (303).
- `tests/test_plan_ask_first_e2e.py`: Coach chat renders numbered `<ol class="bubble-questions">`, preserves blank-line paragraphs in `.bubble-text`, and `/saw/<id>` shows `Refused` tag chip + accepted try + `Total` row.

## Checks run (real outputs)
- `ruff format .`: `338 files left unchanged`
- `ruff check .`: `All checks passed!`
- `lint-imports`: `Analyzed 279 files, 1106 dependencies. Contracts: 6 kept, 0 broken.`
- `pytest -q`: `460 passed, 1 warning in 138.61s (0:02:18)`
- Browser click-through on local test copy (`http://127.0.0.1:8743/`, laptop `1280x800` and phone `390x844`):
  - `/coach?thread=2`: numbered question list inside coach bubble, three visually separate paragraphs in the plan reply bubble, plan card below; zero console errors, no overflow.
  - `/workouts/new` without ERG: Distance 5 km refused (HTTP 422) with `"Without ERG every step must last at least 3 minutes. Use time steps of 3 minutes or more, not distance or calories."`
  - `/settings/profile` → ERG `Yes` → `/workouts/new`: Distance 5 km saved cleanly (`/workouts/3`, `"Work 5 km · No target"`).

## Commits on `gemini/plan-ask-first`
- `27242df` — Add ask-first questions to planning chat replies (Part A)
- `9576a6e` — Update coach wording for ask-first planning and short paragraphs (Part B)
- `fefc979` — Refuse distance and calorie steps without ERG (Part C)
- `fe30add` — Log token total on double-refused coach calls and test What the coach saw (Part D)
- Final commit — Bump version to 2.4.1, move E2E web+coach test to `tests/`, update report, `TRACKER.md`, and `HANDOFF.md`.

## Differences from task file
- Moved the Coach chat + `/saw/<id>` HTML assertions from `cyclotron/web/tests/test_plan_ask_first_ui.py` to `tests/test_plan_ask_first_e2e.py` so `web/tests/` does not import private `coach` internals or name `coach_*` tables (keeps `lint-imports` 6/6 and `tests/test_tables.py` green).

## What I could not check
- A real Plan ahead call (Claude and JP check this).
