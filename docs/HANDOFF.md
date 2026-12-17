# Handoff: Claude (Lead) and Gemini (Senior)

Rewritten by Claude, 11 Dec 2026, after JP set the milestones. Gemini keeps sections 3, 5 and 7 up to date.
Rules for all work: `docs/gemini/rules.md`. Where this file and a brief disagree, this file wins.

## 1. Roles
- **JP, owner:** priorities; says yes to any change to what a page shows or does, any scope cut, and every
  milestone's screens before it is built into the real app.
- **Claude, Lead:** architecture (D2, D3, D4), milestone order, briefs, reviews and merges.
- **Gemini, Senior:** builds what a brief hands over, drafts, checks. Pushes back with reasons; never changes
  architecture or scope alone; never drops or narrows a feature (list it as a scope cut for JP).

## 2. Milestones (JP, 11 Dec)
1. **Calendar as a diary.** Per day: rides, other activities and health, back through history; tap a ride to open
   its activity page. Stored data only, no AI.
2. **Planned sessions.** Add, move and edit future sessions; planned vs done per day.
3. **The coach writes the month** and edits it after rides, through Accept/Decline cards.
4. **Push to the Edge through Intervals.icu.** JP first checks the targets himself: he builds a workout in
   Intervals.icu with absolute watts and bpm and looks at what reaches his Edge.
5. **Flags, FTP and test suggestions, weekly summary.**

## 3. Branches and commits (Lead's call)
`claude/project-thread-rtr81y` is **live**: every push builds `:preview`, which JP runs on his server.
1. **Nothing but docs goes to the live branch until Claude reviews on Tuesday 15 Dec.** Docs-only commits (drafts,
   reports, this file) are fine there.
2. **All code goes on `gemini/<task>` branches**, pushed to origin, never merged by Gemini. Start each from the
   latest live branch; bring in later live changes with `git merge origin/claude/project-thread-rtr81y`; never
   rebase or force-push a pushed branch.
3. **One change per commit**, with a message that says what and why. No mixed commits.
4. **Every task ends with a short report file** in `docs/reports/<task>.md`: what was done, the commits, the
   checks run and their results, anything unsure or left open. Push it to the live branch.
5. A branch is ready only when `ruff format .`, `ruff check .`, `lint-imports` (contracts kept) and `pytest -q` all
   pass on it.
6. The real server app (http://192.168.1.30:8743/) is never touched. Test copies run on JP's laptop only.

## 4. Gemini's work this weekend, in order
| # | Task | Brief | Where | Goes live? |
|---|---|---|---|---|
| a | Milestone 1 screens as a short plain list, ported from v1's calendar | `docs/gemini/task-m1-diary.md` part A | `docs/drafts/m1-diary-screens.md` | Doc only; Claude passes it to JP |
| b | Build milestone 1 and run a test copy on JP's laptop, with a link for him | `docs/gemini/task-m1-diary.md` part B | `gemini/m1-diary` | No: Claude's review Tuesday |
| c | Draft milestones 2 and 3 as plain lists for JP to correct | `docs/gemini/task-m2-m3-drafts.md` | `docs/drafts/` | Doc only |
| d | Keep collecting JP's display issues; fix them for one bundled release | `docs/gemini/task-display-fixes.md` | `gemini/display-fixes` | No: Claude's review Tuesday |
Do b only after a is written; JP's corrections to a, when they come, win over the draft.

## 5. Current state
- Live: `claude/project-thread-rtr81y`, version 2.0.4. Claude back Tuesday 15 Dec, 4pm Berlin.
- Task a (`docs/drafts/m1-diary-screens.md`): finalized with JP's choices (`7cd5c8e`).
- Task b (`gemini/m1-diary`): built, tested, clicked through at laptop & phone widths, pushed to origin, and running locally on JP's laptop at `http://localhost:8750/`; report in `docs/reports/m1-diary.md`. Held for Claude's Tuesday review.
- Task c (`docs/drafts/m2-planned-sessions.md`, `docs/drafts/m3-coach-month.md`): discussed with JP, written, and pushed to live branch (`f0092e1`, `3a257aa`); report in `docs/reports/m2-m3-drafts.md` (includes 7 D2 planning gaps and JP's Tuesday proposals for a Progress page and one-stop Activity page).
- Task d (`gemini/display-fixes`, version 2.0.5): side-by-side audit vs v1 (`docs/gemini/display-issues.md`), all 20 fixes + 9 JP-approved refinements (#21–#29, including 4+8 Home grid, inline units, Breathing rate card, single-headline Fitness card, multi-line FFF & trend-line charts, 4a Dated points, and plain-English 3-part figure guides) built, tested (`252 passed`), verified at laptop & phone widths, reviewed live by JP, and pushed to origin (`e1155bd`); report in `docs/reports/display-fixes.md` (includes JP's Tuesday proposals for a 14-day/5-ride aerobic baseline and onboarding "What next" baseline guide). Held for Claude's Tuesday review.
- Open Gemini branches: `gemini/m1-diary`, `gemini/display-fixes`, `gemini/m2-planned-sessions`.

### Pre-Tuesday Gemini queue (one fresh chat window per item)
Each item below runs in its own fresh chat window. When a window finishes its item, tick it `[x]` here (commit with `[skip ci]`) and tell JP to open a fresh window for the next unchecked item:
- [x] **1. Display audit (Task d):** Done on `gemini/display-fixes` (`e1155bd`), report in `docs/reports/display-fixes.md`.
- [x] **2. Real-ride 5-ride check (D3 §11):** Done (read-only check on 5 files in `m1-diary-test-data/fit/athlete_1/` + 5 rich rides & 20-ride sweep from v1 archive); report in `docs/reports/real-ride-check.md` (100% carried-rule parity; flagged indoor `moving()` NP bug, `find_climbs` 8/12 vs 12/12 ClimbPro recall fix, and `15 kJ/kg` durability step gap).
- [x] **3. Progress & One-stop Activity mockups:** Done (`docs/drafts/progress-page.md` `5a72214`, `docs/drafts/one-stop-activity-page.md` `a91e3bd`, report in `docs/reports/progress-and-activity-mockups.md`); clickable HTML mockups visually reviewed by JP at laptop & phone widths (`http://localhost:8752/`).
- [x] **4a. Build Milestone 2 part 1 — `calendar` module & Workout Builder (`gemini/m2-planned-sessions`):** Done on `gemini/m2-planned-sessions` (`11cc3f5`, `28a2329`; `341 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified). Ready for 4b.
- [x] **4b. Build Milestone 2 part 2 — Calendar planned-session UI (`gemini/m2-planned-sessions`):** Done on `gemini/m2-planned-sessions` (`facbf08`; `344 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); local preview running at `http://127.0.0.1:8743/`, report in `docs/reports/m2-planned-sessions.md`. Held for Claude's review.
- [x] **5. M2 fixes (`gemini/m2-fixes`, v2.1.1):** Done on `gemini/m2-fixes` (`baeea09`, `bbb1eb7`, `2c6af68`, `18e639e`; `354 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/m2-fixes.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **6. Progress page (`gemini/progress-page`, v2.2.0):** Done on `gemini/progress-page` (v2.2.0: 15 kJ/kg durability step + `PROCESSING_VERSION = 7`, goal histories + `target_value`, `calendar.consistency()`, Recent wins stripped from coach, `/progress` page + menu + `/settings/rider` redirect; `368 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/progress-page.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **7. Coach wording (`gemini/coach-wording`, v2.2.1):** Done on `gemini/coach-wording` (v2.2.1: 7 approved pieces in `cyclotron/coach/methods.md` and `docs/d2/coaching-methods.md` under Option A, +546 words / ~764 net tokens, sources in `docs/d2/sports-science-reference.md` §11 & §18, 6 new tests in `test_methods_text.py`; `374 passed`, `lint-imports` 6/6 kept); report in `docs/reports/coach-wording.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **8. M3 slice 1 (`gemini/m3-slice1`, v2.2.2):** Done on `gemini/m3-slice1` (v2.2.2: conn-level session helpers, `Plan`, `window`, `latest_change_id`, read-only `preview`, atomic `accept`, `Stale`/`Refused`, 11 new tests; `385 passed`, `lint-imports` 6/6 kept, no page changed, live app startup & `/calendar` verified); report in `docs/reports/m3-slice1.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **9. M3 slice 2 (`gemini/m3-slice2`, v2.2.3):** Done on `gemini/m3-slice2` (v2.2.3: migration `0002_plan.sql`, `_store` `supersede_open`/`open_actions`/message actions, conversation `card` status, `house.md` + `methods.md`/D2 Q2–Q4 + wording tidy, `EFFORTS["plan"]="high"`, `ACTION_KINDS` + `PLAN_ON = False`, tests; `390 passed`, `lint-imports` 6/6 kept, no page changed, live `/calendar` & `/coach` 200 OK); report in `docs/reports/m3-slice2.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **10. M3 slice 3 (`gemini/m3-slice3`, v2.2.4):** Done on `gemini/m3-slice3` (v2.2.4: `_plan.py`, `_plan_checks.py` + `store_plan_card`, `_store.supersede_open` `exclude_id`, `_plan_part.py` with `bands.above_s` count + `house.md` plan shape & basis rule, `PLAN_REPLY_TOKENS = 6000` & `max_tokens` cut-off message, fake-client tests; `400 passed`, `lint-imports` 6/6 kept, no page changed, live `/calendar` & `/coach` 200 OK); report in `docs/reports/m3-slice3.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **11. M3 slice 4 (`gemini/m3-slice4`, v2.2.5):** Done on `gemini/m3-slice4` (v2.2.5: E1 hard-ride count fix, E2 atomic `store_plan_card`, `coach.decide` plan & dated test cards, `coach.open_plan`, plan card UI & Calendar band, `tools/seed_plan_card.py`; `409 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/m3-slice4.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **12. M3 slice 5 (`gemini/m3-slice5`, v2.3.0):** Done on `gemini/m3-slice5` (v2.3.0: `PLAN_ON = True`, plan cards in Coach chat & ride notes at `suggestions`, `plan` call kind, `"check"` in `PLAN_CAPABLE_KINDS`, D3 §12 token line, E1 stale-card Decline, E2 dated test `Stale`; `418 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/m3-slice5.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **13. M3 slice 6 (`gemini/m3-slice6`, v2.3.1):** Done on `gemini/m3-slice6` (v2.3.1: `Plan ahead` button on Calendar, `POST /calendar/plan-ahead`, `coach.new_plan_thread`, planning chat heading & help line, `Plan ahead: <first words>` chat titles; `425 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/m3-slice6.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review.
- [x] **14. Plan workout wording (`gemini/plan-workout-wording`, v2.3.2):** Built on `gemini/plan-workout-wording` (v2.3.2: `<workout>` format + worked JSON example in `house.md` (+236 words / ~330 tokens), plain item-tag message in `_plan_checks.py`, 4 new tests in `test_plan_workout_wording.py`, `test_methods_text.py` cap updated; `429 passed`, `lint-imports` 6/6 kept, no page changed); report in `docs/reports/plan-workout-wording.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review (not done until a real Plan ahead call on JP's server yields a card).
- [x] **15. Plan fixes (`gemini/plan-fixes`, v2.4.0):** Built on `gemini/plan-fixes` (v2.4.0: parts A–H, 30 agreed items from first real plan — coach voice/text (+172 words / ~240 tokens), 3-minute rule for every step, voice/key/200-word/size/hard checks, 42-day lookback & `ftp_check`, Settings FTP line, plan card/zone chart/plain names/compact Calendar band, CP hidden filter/profile form/ERG fallback, refused calls & totals in What the coach saw + event log kind; `450 passed`, `lint-imports` 6/6 kept, laptop & phone click-through verified); report in `docs/reports/plan-fixes.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review (not done until a real Plan ahead call passes Claude's check).
- [x] **16. Ask first, then plan (`gemini/plan-ask-first`, v2.4.1):** Built on `gemini/plan-ask-first` (v2.4.1: Part A ask-first `questions` vs `action` in planning chat + numbered list in bubble; Part B coach wording in `methods.md`, D2 & `house.md` (+149 words / ~200 tokens); Part C non-ERG refusal for distance & calorie steps; Part D double-refusal token log line, `/saw` test, D2 VO2/easy-ride target proposal, paragraph display confirmed at laptop & phone widths); report in `docs/reports/plan-ask-first.md`, draft PR into `claude/project-thread-rtr81y` waiting for Claude's review (not done until a real Plan ahead call passes).
- [x] **17. Onboarding mock-up (`gemini/onboarding-mockup`, docs and mock-up only, no version bump):** Built clickable HTML mock-up of the 8-step onboarding, Settings > What the coach knows, Start again confirmation, old-chat cutoff state, and What was removed page from `docs/drafts/onboarding.md` (v2 stylesheet + `onboarding.css`, all files `<= 234` lines, 18/18 click-through verified at 1280 px and 390 px, `461 passed`, `lint-imports` 6/6 kept, local preview at `http://127.0.0.1:8754/onboarding.html`); report in `docs/reports/onboarding-mockup.md`, pushed to `gemini/onboarding-mockup` (no `gh` CLI on this machine; Claude opens the draft PR). The real build waits for JP's approval of the mock-up.

## 6. Gotchas
- Only `api.py` is importable; tables are `<module>_<name>`, STRICT, with `athlete_id`; migrations live in the
  module; files at most 300 lines (150 for `api.py`). The size test covers templates, tests and tools too.
- The layers reserved in `.importlinter` are `calendar` (planned sessions, milestone 2) and `dispatch` (push,
  milestone 4). The milestone 1 diary only reads what is stored: it is a page in `web` that asks `activities`,
  `health`, `trends` and `analysis` through their `api.py`. It needs no new tables. If you think it does, stop and
  write why in your report.
- Layout and styles come from v1's final calendar (rule 11). Never design a page from scratch.
- No AI calls in milestone 1. Never commit a key, password or JP's data.

## 7. Recent handoffs (last 5)
- 17 Dec, Gemini: Queue item 17 built — Onboarding mock-up (`gemini/onboarding-mockup`, docs and mock-up only, no version bump): 12 clickable HTML pages + shared CSS/JS in `docs/drafts/mockups/`, 18/18 click-through clean at 1280 px and 390 px, `461 passed`, `lint-imports` 6/6 kept, report in `docs/reports/onboarding-mockup.md`, pushed to origin (no `gh` CLI; Claude opens the draft PR).
- 17 Dec, Claude: Job file `docs/gemini/task-onboarding-mockup.md` written and the onboarding draft saved as `docs/drafts/onboarding.md` (queue item 17, docs only, JP said yes 17 Dec). PR 40 (structured profile task file) closed as superseded.
- 17 Dec, Gemini: Queue item 16 built — Ask first, then plan (`gemini/plan-ask-first`, v2.4.1: Parts A–D, +149 words / ~200 tokens, double-refusal token log line, D2 VO2 target proposal), `460 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/plan-ask-first.md`, draft PR into `claude/project-thread-rtr81y` (not done until a real Plan ahead call passes).
- 17 Dec, Claude: Job file `docs/gemini/task-plan-ask-first.md` written (queue item 16, docs only, JP said yes 17 Dec).
- 17 Dec, Gemini: Queue item 15 built — Plan fixes (`gemini/plan-fixes`, v2.4.0: parts A–H, 30 agreed items from first real plan), `450 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/plan-fixes.md`, draft PR into `claude/project-thread-rtr81y` (not done until a real Plan ahead call passes Claude's check).
- 17 Dec, Claude: Job file `docs/gemini/task-plan-fixes.md` written (queue item 15, docs only, JP said yes 17 Dec).
- 17 Dec, Gemini: Queue item 14 built — Plan workout wording (`gemini/plan-workout-wording`, v2.3.2: `<workout>` format + worked JSON example in `house.md` (+236 words / ~330 tokens), plain item-tag message in `_plan_checks.py`, 4 new tests), `429 passed`, `lint-imports` 6/6 kept, no page changed, report in `docs/reports/plan-workout-wording.md`, draft PR into `claude/project-thread-rtr81y` (not done until a real Plan ahead call on JP's server yields a card).
- 17 Dec, Claude: Job file `docs/gemini/task-plan-workout-wording.md` written (queue item 14, docs only, JP said yes 17 Dec).
- 16 Dec, Gemini: Queue item 13 done — M3 slice 6 (`gemini/m3-slice6`, v2.3.1: `Plan ahead` button on Calendar, `POST /calendar/plan-ahead`, `coach.new_plan_thread`, planning chat heading & help line, `Plan ahead: <first words>` chat titles), `425 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/m3-slice6.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 12 done — M3 slice 5 (`gemini/m3-slice5`, v2.3.0: `PLAN_ON = True`, plan cards in Coach chat & ride notes at `suggestions`, `plan` call kind, `"check"` in `PLAN_CAPABLE_KINDS`, D3 §12 token line, E1 stale-card Decline, E2 dated test `Stale`), `418 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/m3-slice5.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 11 done — M3 slice 4 (`gemini/m3-slice4`, v2.2.5: E1 hard-ride count, E2 atomic `store_plan_card`, `coach.decide` plan & dated test cards, `coach.open_plan`, plan card UI & Calendar band, `tools/seed_plan_card.py`), `409 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/m3-slice4.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 10 done — M3 slice 3 (`gemini/m3-slice3`, v2.2.4: `_plan.py`, `_plan_checks.py` + `store_plan_card`, `_plan_part.py` with `bands.above_s` count + `house.md` plan shape & basis rule, `PLAN_REPLY_TOKENS = 6000` & `max_tokens` cut-off message), `400 passed`, `lint-imports` 6/6 kept, no page changed, live `/calendar` & `/coach` 200 OK, report in `docs/reports/m3-slice3.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 9 done — M3 slice 2 (`gemini/m3-slice2`, v2.2.3: migration `0002_plan.sql`, `_store` supersede & message actions, conversation `card` status, `house.md` + `methods.md`/D2 Q2–Q4 + wording tidy, `EFFORTS["plan"]="high"`, `ACTION_KINDS` + `PLAN_ON = False`), `390 passed`, `lint-imports` 6/6 kept, no page changed, live `/calendar` & `/coach` 200 OK, report in `docs/reports/m3-slice2.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 8 done — M3 slice 1 (`gemini/m3-slice1`, v2.2.2: conn-level session helpers, `Plan`, `window`, `latest_change_id`, read-only `preview`, atomic `accept`, `Stale`/`Refused`, 11 new tests), `385 passed`, `lint-imports` 6/6 kept, no page changed, live `/calendar` 200 OK, report in `docs/reports/m3-slice1.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Claude: M3 draft rewritten (docs only): one or two weeks at a time, plan card with a single `calendar.accept` step, six build slices in section 9 of `docs/drafts/m3-coach-month.md`. Nothing is queued for Gemini until JP says yes to build.
- 16 Dec, Gemini: Queue item 7 done — Coach wording (`gemini/coach-wording`, v2.2.1: 7 approved pieces in `methods.md` & `docs/d2/coaching-methods.md` under Option A, +546 words / ~764 net tokens, sources in `sports-science-reference.md` §11 & §18, 6 tests in `test_methods_text.py`), `374 passed`, `lint-imports` 6/6 kept, no page changed, report in `docs/reports/coach-wording.md`, draft PR into `claude/project-thread-rtr81y`.
- 16 Dec, Gemini: Queue item 6 done — Progress page (`gemini/progress-page`, v2.2.0: 15 kJ/kg durability step + `PROCESSING_VERSION = 7`, `target_value` + `/history/{watts_at_z2,best_5min,best_20min}` + `.ln-goal`, `calendar.consistency()`, Recent wins in `dataprofile` stripped in `coach/_parts.py`, `/progress` page + 6-item menu + `/settings/rider` redirect), `368 passed`, `lint-imports` 6/6 kept, laptop & phone click-through clean, report in `docs/reports/progress-page.md`, draft PR into `claude/project-thread-rtr81y`.
