# Modularity and Claims Check Report (CycloTron Coach 2.0.3)

- **Reviewer:** Independent review (no application code modified)
- **Date:** 2026-12-11
- **Repository / Branch / Commit:** `cyclotron-coach`, branch `claude/project-thread-rtr81y`, HEAD `9fc487c` (`Version 2.0.3`)
- **v1 Reference Checked:** sibling repo `CycloTron` at `origin/main` commit `1237691` (v1.1.1; note local `main` in `CycloTron` was 17 commits behind `origin/main`, so v1 comparisons were run directly against `1237691` via `git show`)

---

## Claims That Are False or Only Partly True

Out of 13 claims checked in Part 2: **10 are true**, **3 are partly true**, and **0 are false**.

- **Claim 3 (partly true):** Inside `cyclotron/`, every Python file is ≤ 300 lines (max 298) and every HTML template is ≤ 100 lines. However, `tests/fit_samples.py` is **685 lines**, and `tests/test_file_sizes.py` only inspects `cyclotron/**/*.py` — it does not check `tests/`, `tools/`, or `.html` templates.
- **Claim 6 (partly true):** Settings (`sections.html`, `_form.html`, `settings/*.html`), `login.html`, `signup.html`, and `base.html` follow v1 closely, but several v2 pages diverge structurally from their v1 counterparts (even where they reuse v1 CSS classes): `activity.html` swaps Coach notes into `.page-main` and omits v1's map/chart/tabs/devices; `coach.html` is a multi-thread chat UI rather than v1 `coach_messages.html`'s collapsible flag cards; `activities.html` at commit `1a7135b` lacked v1's sport filter bar and per-sport columns (added later in 2.0.3 / `9fc487c`); `home.html` omits v1's collapsible Hide/Show toggles and `.focus-cols` 3-column grid; `history.html` omits v1 `card.html`'s previous/next date arrows; and `saw.html` / `error.html` have no equivalent v1 layout.
- **Claim 7 (partly true):** The intent UI, 6 test options, and downstream use of `analysis.kind(...)` in trends, heart-rate check, comparable rides, and typical rides are all true. However, `science/_protocols.py` only defines **4** FTP test functions (`from_20min`, `from_8min`, `from_ramp`, `from_progression`), not six — `test_5min` (`science/_vo2max.py`) and `test_cp` (`science/_cp.py`) live elsewhere, and `activities/_input.py:20-27` hardcodes the 6-test list independently.

---

## Part 2: Verification of Claude's Claims

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | Modules only use each other through `api.py`; `lint-imports` reports 6 contracts kept, 0 broken. | **true** | `lint-imports` analyzed 209 files / 613 dependencies and reported `Contracts: 6 kept, 0 broken` (all 6 contracts KEPT). Independent AST scan of production code and regex scan of all `.py` files (including tests) found `0` cross-module imports of `cyclotron.<module>._*`. |
| 2 | Each module owns its own tables and no module reads another module's tables (`tests/test_tables.py`). | **true** | All 4 tests in `tests/test_tables.py` pass (`pytest -q`). All 27 tables defined across the 12 modules with migrations follow `<module>_<name>` (`activities_keep_label` dropped in `0002_intent.sql`, leaving 26 live tables), are `STRICT`, carry `athlete_id INTEGER NOT NULL` (outside `SHARED`), and independent SQL regex scan found `0` cross-module `FROM`/`JOIN`/`INTO`/`UPDATE` references. |
| 3 | No Python file or template is over the house limit of 300 lines (`tests/test_file_sizes.py`). | **partly true** | In `cyclotron/`, `0/169` `.py` files exceed 300 lines (largest: `cyclotron/science/_ride_parts.py` at 298; largest `api.py`: `cyclotron/sync/api.py` at 143 ≤ 150) and `0/28` templates exceed 300 lines (largest: `home.html` at 100). **However**, `tests/fit_samples.py` is **685 lines**, and `tests/test_file_sizes.py:5-15` only scans `cyclotron/**/*.py` (neither `tests/` nor `.html` templates are checked). |
| 4 | `pytest -q` passes with 235 tests. | **true** | `pytest -q` as checked out ran cleanly: `235 passed, 1 warning in 74.62s` (the single warning is an upstream `opentelemetry._logs` deprecation inside FastAPI). |
| 5 | Commit `1a7135b` changed only page markup, layout, styles, Settings section URLs, dots on step charts, and "Coach note" / "Coach asked" wording; no saving, calculation or coaching logic changed (`git diff 34991d1 1a7135b`). | **true** | `git diff --stat 34991d1 1a7135b` touches 33 files, all in `cyclotron/web/` and `docs/` (`docs/d4/screens.md` + `docs/reviews/modularity-check.md` from intermediate commit `0eda0ad`). Zero files outside `web/` changed. Non-template Python diffs in `web/` are strictly: `_activity.py:31` (`"Coach note"` / `"Coach asked"`), `_chart.py:88` (removed `steps or` guard on `dots`), `_common.py:61-73` (date filters & icon globals), `_icons.py` (v1 icons), and `_sections.py`/`_settings.py`/`_numbers.py`/`_profile.py`/`_rider.py` (splitting Settings to `/settings/{numbers,coach,profile,rider,garmin,log,anthropic}` and updating redirects). No saving, calculation, or coaching logic changed. |
| 6 | After `1a7135b`, each v2 page takes its structure from the equivalent v1 page (Home, Activities, activity page, figure history, Settings, coach chat). Name any v2 page whose layout does not follow v1. | **partly true** | Settings (`sections.html`, `_form.html`, `settings/*.html`), `login.html`, `signup.html`, and `base.html` follow v1 (`1237691`). Pages whose layout/structure diverges from v1: **(1) `activity.html`** puts Coach notes in `.page-main` (left) and Your log in `.page-side` (right) (`activity.html:91-94`), omitting v1 `activity_page.html`'s map, chart, tabs, and devices (where Coach notes + Log stacked in `.page-side`); **(2) `coach.html`** is a multi-thread chat UI (`.gcard` + `.activity-row` + reply form) rather than v1 `coach_messages.html`'s `<details class="msg">` flag list; **(3) `activities.html` at `1a7135b`** lacked v1's sport filter bar and 3–5 per-sport columns (only added in 2.0.3 / `9fc487c`); **(4) `home.html`** omits v1's collapsible `.section-toggle` Hide/Show sections and `.focus-cols` 3-column grid; **(5) `history.html` / `_history_body.html`** omits v1 `card.html`'s `<nav class="period-steps">` previous/next date navigation; **(6) `saw.html` & `error.html`** have no v1 template layout (`saw.html` is a single `<details open><pre>`). |
| 7 | Ride label replaced by "What did you set out to do?" (Unstructured, Easy, Steady, Hard, Test); Test offers all six tests from `science/_protocols.py`; trends, heart-rate check, comparable rides and typical rides use `analysis` kind, not the athlete's answer. | **partly true** | `activities/_input.py:12-27` and `web/templates/_intent.html:5-19` implement "What did you set out to do?" with Unstructured, Easy, Steady, Hard, and Test (6 tests). Trends (`trends/_history.py:63`), heart-rate check (`analysis/_hr_check.py:55`), comparable rides (`coach/_parts.py:87,92`), and typical rides (`dataprofile/_rides.py:23`, `dataprofile/_parts.py:84`) all use `analysis.kind(...)`. **However**, `science/_protocols.py:17-31` only defines **4** FTP test functions (`from_20min`, `from_8min`, `from_ramp`, `from_progression`); `test_5min` (`science/_vo2max.py`) and `test_cp` (`science/_cp.py`, noted at `_protocols.py:3`) are not in `_protocols.py`, and `activities/_input.py` hardcodes the 6-test list independently. |
| 8 | Off-day box is gone, every ride counts in trends, and the answer to the heart-rate question ("anything going on?") is sent to the coach as a note in its package. | **true** | `activities/migrations/0002_intent.sql:18-19` drops `off_day` and `activities_keep_label`; grep across `cyclotron/` finds no remaining off-day UI or logic. `trends/_history.py:45-68` includes every non-hidden activity with a valid bundle. `web/_activity.py:93-98` saves `check_note` via `activities.answer_check`, `analysis/api.py:46-50` reads it, and `coach/_package.py:54-60,134` sends `package["log"]["hr_check"]["athlete_said"]` to the coach. |
| 9 | A change in Settings > Your numbers applies from today, earlier rides keep their figures, and trends are worked out again afterwards. | **true** | `web/_numbers.py:72,81,86,92` saves values dated `today` (athlete timezone) and calls `sync.on_values_changed(me["id"], today)`. `sync/api.py:100-108` calls `analysis.reprocess_from(athlete_id, day)` (which selects `activities.list(..., start=day.isoformat())`, leaving earlier rides untouched unless on an older `PROCESSING_VERSION`, `analysis/api.py:40-43`) then `_work.refresh_after(athlete_id, day)` → `trends.refresh_from()` and `dataprofile.refresh()` (`sync/_work.py:25-30`). |
| 10 | Migration `activities/migrations/0002_intent.sql` maps endurance→steady; tempo/sweet_spot/threshold/vo2max/anaerobic→hard; group/gran_fondo/brevet/commute→unstructured; tests unchanged. | **true** | `cyclotron/activities/migrations/0002_intent.sql:9-16` runs the exact `CASE` update: `easy`→`easy`, `endurance`→`steady`, `('tempo', 'sweet_spot', 'threshold', 'vo2max', 'anaerobic')`→`hard`, `('group', 'gran_fondo', 'brevet', 'commute')`→`unstructured`, `ELSE label` (leaving `test_*` untouched). |
| 11 | Old `web/_more.py` split by page; figure chart (`web/_chart.py`, `static/chart.js`) written fresh; files taken from v1: `web/_icons.py` (docstring notes it), `templates/_form.html`, `static/style.css` (v1 unchanged + v2 additions only at the end). | **true** | `git log -- cyclotron/web/_more.py` shows `_more.py` (85 lines) removed in `34991d1` and split into `_history.py`, `_numbers.py`, `_rider.py`, `_settings.py`, `_coach_chat.py`. `web/_chart.py` (91 lines) and `static/chart.js` (51 lines) are rewritten for continuous date points (reusing only the 11-line `nice_ticks` formula and pointer/key pattern, both acknowledged in comments). Against v1 `1237691`: `web/_icons.py` matches `app/icons.py` except its 2-line docstring attributing v1; `templates/_form.html` is 11/11 lines identical; `static/style.css` lines 1–1106 have `0` diffs from v1 `1237691` with all 35 v2 lines appended at lines 1107–1141. (Non-code static assets `favicon.svg` and `fonts/*` are also byte-identical to v1.) |
| 12 | Agreed 2.0.2 items built: figure history chart with axes & cursor pop-out; Your numbers with zones & copy-to-Garmin prompt; read-only rider profile; help line for coach settings, intensity mix & ERG; Home sync line & warnings (errors, missing numbers, storage); uncapped bikes/injuries/goals/other activities; Garmin & Anthropic key help + key test button; version in Settings. | **true** | Verified across code: chart & cursor (`web/_chart.py`, `static/chart.js`, `_history_body.html`); Your numbers, zones & copy-to-Garmin prompt (`web/_numbers.py:22-41`, `settings/numbers.html:29-40`); read-only rider profile (`web/_rider.py`, `settings/rider.html`); `HELP` lines (`web/_common.py:28-37`, `settings/coach.html:5`, `settings/profile.html:17,28,59-61`); Home sync line & warnings (`web/_home.py:51-59`, `home.html:11-16`); uncapped lists (`web/_profile.py:27-53,110-112`, `athletes/_profile_models.py:59,88,102,138`); Garmin & Anthropic key help + Anthropic `Test key` button (`settings/garmin.html:5-6`, `settings/anthropic.html:3-4,14`, `web/_settings.py:100-104`); version in Settings (`sections.html:9`). |
| 13 | Version 2.0.3 (`9fc487c`): Activities is v1's list (sport filter, per-sport figures, coaching state under name); Home says "Last night" and uses same rows (last 5); figure history opens as pop-out (Home cards, Your numbers, See also) closing on outside tap/close/Esc/Back while `/history` still works; top bar stays on screen; nothing else changed in what pages do. | **true** | Verified in `git show 9fc487c`: `web/_rows.py:10-23,39-69`, `activities.html`, `_act_rows.html`, `activities/_store.py:180-189` implement the sport filter, exact per-sport columns, and coaching state line; `home.html:29,98` and `web/_home.py:24,107` rename to "Last night" and render last 5 activities via `_act_rows.html` (which incidentally removes the old inline "Open in Garmin Connect" link from Home rows, matching v1 where it lives on the activity page); `popout.js:21-75`, `_history.py:93,110`, `_history_pop.html`, `home.html` (all figure cards except Cycling VO2 max, which had no history route before 2.0.3), `settings/numbers.html`, and `_history_body.html` wire `data-pop` and preserve standalone `/history/{key}`; `style.css:1131-1132` makes `.topbar` sticky and `.drawer` fixed. No other page behaviour changed. |

---

## Part 1: ISO/IEC 25010:2023 Maintainability Review

### Summary Table

| Sub-characteristic | Score (1–5) | Key Figures |
| --- | :---: | --- |
| **Modularity** | **4** | 15 modules, 8 layers; `0` private-module bypasses (`lint-imports` 6/6 kept, 209 files, 613 deps); `0` import cycles; `0` cross-module SQL table references (26 live tables); mean fan-out `4.1` (range 0–13); `api.py` 5–143 lines (`science/api.py` has 92 exports, no `__all__`). |
| **Reusability** | **4** | `science` (119 funcs, 0 upward deps, 0 I/O) and `fit` (17 funcs, 0 upward deps, 0 DB tables) are cleanly isolated; `6` small cross-module duplications found (rounding, clock/km formatting, `0.95` factor, profile enums, `.write-check` probe). |
| **Analysability** | **4** | `0/169` `cyclotron/` `.py` files > 300 lines (max 298); `0/28` templates > 300 lines (max 100); `4` prod functions > 50 lines (max 90); `radon cc` avg **A (4.51)** across 902 blocks (`2` rank F: CC 45, 43; `11` rank D); `18/18` `platform.log` calls tag module, though `settings/log.html` hides the module column. |
| **Modifiability** | **4** | Add figure to Home: 1 module / 5 files (existing metric) or 3 modules / ~10 files (new trend); Change FTP zone %: **1 module / 1 prod file** (`science/_zones.py`, +1 if bumping `PROCESSING_VERSION`); Add Garmin data type: 2 modules / 3 files (ingest+store; `sync` = 0) or 5 modules / ~11–12 files (end-to-end). |
| **Testability** | **4** | `pytest -q`: **235/235 passed** (74.6s); `15/15` modules tested (`0` untested modules; range 1–76 test functions/module + 6 cross-cutting tests); `0` tests require network, real Garmin, or real Anthropic accounts. |

---

### 1. Modularity — Score: 4 / 5

**Measured figures:**
- **Boundary enforcement:** `lint-imports` analyzed 209 files and 613 dependencies: **6 contracts kept, 0 broken** (`layers`, `interfaces`, `garmin-lib`, `fit-lib`, `anthropic-lib`, `web-lib`).
- **Private-module bypasses:** `0` across production code (AST scan) and `0` across all `.py` files including tests (regex scan for `cyclotron.<module>._*`).
- **Import cycles:** `0` (verified by DFS over the module dependency graph and enforced by `.importlinter` `exhaustive = True`).
- **Cross-module SQL:** `0` references to another module's tables across all 117 production files (`tests/test_tables.py` 4/4 passing + independent regex scan of SQL `FROM`/`JOIN`/`INTO`/`UPDATE` against all 27 migration-defined tables).

**Per-module fan-out, fan-in, and `api.py` surface (production code):**

| Module | Fan-out | Fan-in | Depends on | `api.py` lines | Exported names | `__all__` |
| --- | :---: | :---: | --- | :---: | :---: | :---: |
| `platform` | 0 | 12 | — | 44 | 17 | Yes |
| `science` | 0 | 6 | — | 96 | 92 | **No** |
| `fit` | 0 | 2 | — | 19 | 6 | Yes |
| `accounts` | 1 | 1 | `platform` | 37 | 13 | Yes |
| `garmin` | 1 | 2 | `platform` | 49 | 12 | Yes |
| `health` | 1 | 6 | `platform` | 5 | 5 | Yes |
| `settings` | 1 | 2 | `platform` | 9 | 3 | Yes |
| `activities` | 2 | 6 | `fit`, `platform` | 48 | 19 | Yes |
| `athletes` | 2 | 6 | `platform`, `science` | 80 | 27 | Yes |
| `analysis` | 6 | 5 | `activities`, `athletes`, `fit`, `health`, `platform`, `science` | 69 | 11 | Yes |
| `trends` | 6 | 4 | `activities`, `analysis`, `athletes`, `health`, `platform`, `science` | 46 | 11 | Yes |
| `dataprofile` | 7 | 3 | `activities`, `analysis`, `athletes`, `health`, `platform`, `science`, `trends` | 67 | 4 | Yes |
| `sync` | 8 | 1 | `activities`, `analysis`, `athletes`, `dataprofile`, `garmin`, `health`, `platform`, `trends` | 143 | 8 | Yes |
| `coach` | 9 | 1 | `activities`, `analysis`, `athletes`, `dataprofile`, `health`, `platform`, `science`, `settings`, `trends` | 41 | 20 | Yes |
| `web` | 13 | 0 | all except `fit` and `web` | 6 | 1 | Yes |

**Reason for score (4/5):** Enforcement is strong and real — zero bypasses, zero cycles, zero cross-module SQL, and external SDKs (`garmin_personal_api`, `garmin_fit_sdk`, `anthropic`, `fastapi`) are strictly quarantined to single owner modules. Deductions from 5: `science/api.py` exports 92 symbols without `__all__` (including low-level helpers), `sync/api.py` (143 lines) embeds scheduling/locking orchestration directly in `api.py` rather than delegating to private files, and `web/_rows.py` performs speed/pace calculations and half-up rounding despite D3 §1.1's "display only" rule.

---

### 2. Reusability — Score: 4 / 5

**Measured figures:**
- **`science` purity:** 17 private files, 119 top-level functions (92 non-underscore, 27 helpers). External imports: stdlib (`dataclasses`, `datetime`, `decimal`, `math`, `statistics`) + `numpy` only. `0` upward/sibling module imports, `0` database or file I/O.
- **`fit` purity:** 3 private files, 17 top-level functions (9 non-underscore, 8 helpers). External imports: stdlib + `garmin_fit_sdk` only. `0` upward/sibling module imports, `0` DB tables.
- **Duplicated logic across modules (6 concrete items):**
  1. **Half-up rounding:** `cyclotron/science/_rounding.py:11-32` (`dec()`) vs `cyclotron/web/_rows.py:26-28` (`dec()`).
  2. **Duration formatting (`h:mm:ss` / `m:ss`):** `cyclotron/science/_rounding.py:43-48` (`clock()`, rounds half-up via `whole()`) vs `cyclotron/web/_common.py:116-121` (`duration()`, truncates via `int()` — subtle inconsistency on fractional seconds).
  3. **Distance `km` formatting:** `cyclotron/science/_rounding.py:75-77` (`km()`, half-up 1 decimal) vs `cyclotron/web/_common.py:158` (`f"{m / 1000:.1f} km"`, banker's rounding) vs `cyclotron/web/_rows.py:43` (`dec(dist / 1000, 2)`).
  4. **20-minute FTP factor (`0.95`):** defined in 3 modules — `cyclotron/science/_protocols.py:6` (`TWENTY_MIN_FACTOR`), `cyclotron/athletes/_values.py:23` (`TEST_FACTOR`), and `cyclotron/trends/_days.py:21,45` (`EFTP_FACTOR`, computing `science.whole(watts * EFTP_FACTOR)` instead of reusing `science.from_20min`).
  5. **Coach profile choice lists (`DAYS`, `COMPANY`, `STYLES`, `GOAL_TYPES`, `MEASURES`):** duplicated across `cyclotron/athletes/_coach_profile.py:45-68`, `cyclotron/athletes/_profile_models.py:15-17`, and `cyclotron/web/_profile.py:14-24`.
  6. **Data-directory writability probe:** `cyclotron/platform/_paths.py:33-41` (`data_writable()`) duplicated verbatim in `cyclotron/web/_app.py:42-48` (`healthz()`). (Within `web`, the figure-to-icon dict is also duplicated verbatim in `templates/history.html:4-6` and `templates/_history_pop.html:3-5`.)

**Reason for score (4/5):** `science` and `fit` are genuinely standalone, reusable libraries with zero leakage from storage or web layers. The six duplications above are small and straightforward to consolidate.

---

### 3. Analysability — Score: 4 / 5

**Measured figures:**
- **Largest 10 Python files in `cyclotron/` (0 of 169 over 300 lines):**
  1. `cyclotron/science/_ride_parts.py` — 298 lines
  2. `cyclotron/athletes/_coach_profile.py` — 295 lines
  3. `cyclotron/science/_sections.py` — 294 lines
  4. `cyclotron/fit/_read.py` — 257 lines
  5. `cyclotron/garmin/_fetch.py` — 248 lines
  6. `cyclotron/activities/_store.py` — 236 lines
  7. `cyclotron/coach/tests/test_coach.py` — 228 lines
  8. `cyclotron/science/_timeline.py` — 217 lines
  9. `cyclotron/athletes/_values.py` — 211 lines
  10. `cyclotron/fit/_names.py` — 210 lines
  *(Outside `cyclotron/`: `tests/fit_samples.py` is 685 lines; `tools/traceability.py` is 282 lines. Templates: largest is `home.html` at 100 lines, 0/28 > 300. Static: `style.css` is 1,141 lines inherited from v1.)*
- **Production functions over 50 lines (4 total; 0 in tests):**
  1. `cyclotron/athletes/_coach_profile.py:101-190` `clean()` — 90 lines
  2. `cyclotron/analysis/_cycling.py:16-80` `figures()` — 65 lines
  3. `cyclotron/activities/_store.py:71-123` `add_from_fit()` — 53 lines
  4. `cyclotron/coach/_package.py:102-152` `activity_package()` — 51 lines
- **Cyclomatic complexity (`radon cc -s -a cyclotron`):** **902 blocks analyzed, average A (4.51)**.
  - Rank **F** (>40): **2** — `athletes/_coach_profile.py:101 clean()` (**45**), `analysis/_cycling.py:16 figures()` (**43**).
  - Rank **E** (31–40): **0**.
  - Rank **D** (21–30): **11** — `analysis/_session.py:70 load()` (28), `web/_profile.py:74 flat()` (28), `trends/_history.py:43 load()` (27), `web/_profile.py:42 sections()` (25), `fit/_read.py:64 value_for()` (22), `science/_execution.py:133 scored()` (22), `coach/_checks.py:55 action()` (21), `coach/_history.py:14 history()` (21), `coach/_view.py:81 needs_you()` (21), `science/_ride_parts.py:125 efforts()` (21), `web/_history.py:93 history()` (21).
  - Rank **C** (11–20): **57** (55 prod, 2 tests).
- **Logging and error attribution:** All **18** `platform.log(...)` call sites (`accounts`, `activities`, `analysis`, `coach`, `dataprofile`, `garmin`, `platform`, `sync`) pass the originating module name into `platform_events.module`, and exception handlers include `type(exc).__name__` + message (`analysis/api.py:25-28`, `dataprofile/api.py:45`, `sync/_runs.py:44-45`, `sync/api.py:138`). However:
  - `cyclotron/web/templates/settings/log.html:5-7` displays `utc`, `kind`, `level`, and `text`, **omitting `e.module`**, so in the UI an operator sees `"Processing"` or `"Activities"` rather than which module logged it (`analysis` vs `dataprofile`, `garmin` vs `activities` vs `sync`).
  - `cyclotron/web/_app.py:55-59` catches `HTTPException` only; unhandled 500 exceptions in web routes are not written to `platform_events` (relying on container stdout/uvicorn logs).
- **Design-doc alignment (`docs/d3/technical-design.md`):** Most of the architecture matches D3 accurately. Three documented details have drifted from code: (a) D3 §4 states "There is no sign-up page or route", whereas `web/_auth.py:50-76` implements `/signup` (auto-closing at 2 accounts); (b) D3 §5 describes an onboarding coach chat, whereas commit `09facbc` replaced it with the plain profile form in `web/_profile.py` (leaving `coach/onboarding.md` unused in the UI flow); (c) D3 §7.2 states "What the coach saw" shows readable sections, a raw-text toggle, and token counts, whereas `web/templates/saw.html:1-7` renders only a raw `<pre>` block.

**Reason for score (4/5):** Very low average complexity (A 4.51), concise module docstrings explaining intent, and consistent file sizing make the codebase easy to read and trace. Deducted 1 point for the two rank-F functions (`clean()` CC 45, `figures()` CC 43), frequent compressed single-line `# fmt: skip` dict/list comprehensions that trade vertical lines for horizontal density to stay under 300 lines, and `module` not shown in the event log UI.

---

### 4. Modifiability — Score: 4 / 5

**Three realistic change impact counts:**

1. **Add a new figure to Home (and its history pop-out):**
   - *Already stored in `trends` / `dataprofile` / `health` / `athletes`:* **1 module (`web`), 5 files** — `web/_home.py`, `web/templates/home.html`, `web/_history.py` (`FIGURES`, `RELATED`), `web/templates/history.html`, `web/templates/_history_pop.html` (the last two both repeat the `icons` dict; would be 4 files once deduplicated).
   - *New derived daily figure:* **3 modules (`science`, `trends`, `web`), ~10 files** (`science/_*.py`, `science/api.py`, `trends/migrations/0002_*.sql`, `trends/_days.py`, `trends/_store.py`, plus the 5 `web` files; 4 modules if `analysis` must extract a new per-ride metric first).
2. **Change the FTP zone percentages:**
   - **1 module (`science`), 1 production file:** `cyclotron/science/_zones.py:20` (`POWER_PERCENTS`). `web/_numbers.py:26` reads `science.POWER_PERCENTS` directly, so zone tables and zone calculations update automatically.
   - If existing historical rides should be reprocessed under the new zones: **2 modules, 2 production files** (+ `cyclotron/analysis/_process.py` `PROCESSING_VERSION` bump). Plus 2 test files (`science/tests/test_zones.py`, `tests/test_annex_constants.py`).
3. **Add a new Garmin data type (e.g., a new daily health metric from Garmin Personal API):**
   - *Fetch and store only:* **2 modules (`garmin`, `health`), 3 files** — `garmin/_fetch.py` (`RANGE_KINDS` / `DAY_KINDS`; `garmin/api.py` derives `HEALTH_KINDS` automatically, and `sync/_work.py:65` loops `garmin.HEALTH_KINDS`, so **`sync` touches 0 files**), `health/migrations/0002_*.sql`, `health/_days.py` (`COLUMNS`, `figures()`). (Add `garmin/_responses.py` only if a custom empty-response rule is needed.)
   - *End-to-end (fetch, store, trend, send to coach, show on Home + history):* **5 modules (`garmin`, `health`, `trends`, `coach`, `web`), ~11–12 files** (adding `trends` migration + `_history.py` + `_days.py`/`_markers.py` + `_store.py`, `coach/_parts.py`, and `web/_home.py` + `_history.py` + templates).

**Reason for score (4/5):** Localization is strong — changing FTP zone percentages is a true 1-file edit, and adding a Garmin health kind requires zero orchestration edits in `sync`. Minor friction comes from the small duplicated dicts/helpers noted under Reusability and implicit dict-key contracts between `analysis`/`trends`/`dataprofile` and `web`.

---

### 5. Testability — Score: 4 / 5

**Measured figures:**
- **`pytest -q` as checked out:** **235 passed, 0 failed, 0 skipped** (74.62s; 1 upstream deprecation warning).
- **Modules with no tests:** **0 / 15**.
- **Tests needing network, real Garmin, or real Anthropic account:** **0 / 235** (`conftest.py` isolates `CYCLOTRON_DATA_DIR` to `tmp_path`; `garmin`, `coach`, `sync`, and `web` tests fake external clients via `monkeypatch`).
- **Tests per module (214 `test_*` functions → 235 collected tests with parametrization):**

| Scope | Test files | `test_*` functions | Scope | Test files | `test_*` functions |
| --- | :---: | :---: | --- | :---: | :---: |
| `science` | 15 | 76 | `platform` | 3 | 11 |
| `analysis` | 3 | 19 | `accounts` | 1 | 5 |
| `trends` | 2 | 19 | `dataprofile` | 1 | 5 |
| `web` | 2 | 16 | `sync` | 1 | 5 |
| `athletes` | 2 | 15 | `garmin` | 1 | 4 |
| `coach` | 1 | 13 | `health` | 1 | 2 |
| `activities` | 1 | 12 | `settings` | 1 | 1 |
| `fit` | 1 | 11 | Top-level `tests/` | 3 | 6 |

**Reason for score (4/5):** 100% module coverage, zero external dependencies, automated architecture guards (`test_tables.py`, `test_annex_constants.py`, `test_file_sizes.py`, `lint-imports`), and clean green runs out of the box. Deductions: `health` (2 tests) and `settings` (1 test) have very thin edge-case coverage, and the 74s test time (driven largely by FIT synthesis/decoding across fixtures) is slightly slow for tight edit-test loops, though reasonable for a two-person app.

---

### Plain-English Assessment

- **Does this codebase follow modular design?** **Yes.** Modularity here is structural and machine-checked, not cosmetic. All 15 modules sit in an enforced 8-layer acyclic hierarchy (`lint-imports` 6/6 kept), communicate strictly through `api.py` (0 private bypasses), own their own tables (0 cross-module SQL), and isolate every external integration (`garmin_personal_api`, `garmin_fit_sdk`, `anthropic`, `fastapi`) inside a single module.
- **Where does it fall short?** Two rank-F complexity hotspots (`athletes/_coach_profile.py:clean()` at CC 45 and `analysis/_cycling.py:figures()` at CC 43); six small cross-module duplications (rounding, clock/km formatting, `0.95`, profile enums, `.write-check`); minor calculation leakage in `web/_rows.py`; a wide 92-export `science/api.py` without `__all__`; `settings/log.html` hiding the logged `module` column; and minor `docs/d3/technical-design.md` drift.
- **Is `cyclotron/web/` split into pages with clear jobs, or is it a dump?** **Split into pages with clear jobs — not a dump.** Following the removal of `_more.py` in `34991d1`, `cyclotron/web/` has 16 small files (6–158 lines, median 83): ten single-purpose route files (`_auth.py`, `_setup.py`, `_profile.py`, `_home.py`, `_history.py`, `_numbers.py`, `_rider.py`, `_activity.py`, `_coach_chat.py`, `_settings.py`) and six focused presentation helpers (`_app.py`, `_common.py`, `_sections.py`, `_rows.py`, `_chart.py`, `_icons.py`). Only `_rows.py` (speed/pace arithmetic and local rounding), `_app.py` (duplicate write probe), and `_profile.py` (CC 25/28 form mapping) show minor roughness.
- **Proportion note (two-person home app — NOT counted as defects):** Plain dicts across module interfaces (instead of typed DTO classes per layer), single-process in-memory per-athlete sync locks (`sync/_runs.py`), single SQLite database without read/write pooling, server-rendered Jinja templates with minimal vanilla JS instead of a frontend build toolchain, and carrying v1's 1,141-line `style.css` verbatim are all proportionate choices for a two-user ZimaOS home app and are not defects.

---

## Findings

1. **High cyclomatic complexity in `athletes/_coach_profile.py:clean()` and `analysis/_cycling.py:figures()`**
   - **Location:** `cyclotron/athletes/_coach_profile.py:101-190`, `cyclotron/analysis/_cycling.py:16-80`
   - **Figure:** `clean()` is 90 lines with CC **45** (rank F); `figures()` is 65 lines with CC **43** (rank F) (`radon cc -s -a cyclotron`).
   - **Severity:** medium
   - **Suggested fix:** Split `clean()` into a per-section dispatch dictionary of small cleaner functions (one per data section), and decompose `figures()` into cohesive helpers (e.g., `_core_metrics()`, `_cp_and_w_prime()`, `_efforts_and_terrain()`, `_aerobic_and_durability()`).

2. **Presentation layer (`web/_rows.py`) duplicates half-up rounding and computes speed/pace directly**
   - **Location:** `cyclotron/web/_rows.py:26-28,48-51`, `cyclotron/web/_common.py:116-121,158` vs `cyclotron/science/_rounding.py:26-48,75-77`
   - **Figure:** 3 formatting/rounding functions duplicated across `web` and `science`, with a rounding divergence (`web._common.duration()` truncates via `int()` while `science.clock()` rounds half-up; `web._common.km` uses float banker's rounding while `science.km()` uses half-up).
   - **Severity:** medium
   - **Suggested fix:** Have `web/_rows.py` and `web/_common.py` import and reuse `science.dec`, `science.clock`, and `science.km` (keeping `web` consistent with Garmin Connect half-up rounding everywhere), and consider providing precomputed speed/pace or delegating formatting through a single helper so `web` stays display-only per D3 §1.1.

3. **Duplicated coach-profile choice constants and 20-minute FTP factor (`0.95`)**
   - **Location:** `cyclotron/athletes/_coach_profile.py:45-68`, `cyclotron/athletes/_profile_models.py:15-17`, `cyclotron/web/_profile.py:14-24`; and `cyclotron/science/_protocols.py:6`, `cyclotron/athletes/_values.py:23`, `cyclotron/trends/_days.py:21,45`
   - **Figure:** Profile choice lists (`DAYS`, `COMPANY`, `STYLES`, `GOAL_TYPES`, `MEASURES`) defined in 3 places; `0.95` factor defined in 3 modules.
   - **Severity:** low
   - **Suggested fix:** Export `DAYS`, `MEASURES`, `CHOICES` from `athletes.api` and consume them in `web/_profile.py` (and `_profile_models.py`); reuse `science.from_20min()` (or an exported `TWENTY_MIN_FACTOR`) in `trends/_days.py` and `athletes/_values.py`.

4. **Duplicated data-directory writability check in `web/_app.py` and history icon map in templates**
   - **Location:** `cyclotron/web/_app.py:42-48` vs `cyclotron/platform/_paths.py:33-41`; `cyclotron/web/templates/history.html:4-6` vs `cyclotron/web/templates/_history_pop.html:3-5`
   - **Figure:** 2 exact code/template duplications.
   - **Severity:** low
   - **Suggested fix:** Replace `web/_app.py:42-48` with `writable = platform.data_writable()`, and pass `icon` (or move the figure→icon mapping) from `web/_history.py` once so both templates share it.

5. **Event log UI hides the `module` column and web 500s are not recorded in `platform_events`**
   - **Location:** `cyclotron/web/templates/settings/log.html:5-7`, `cyclotron/web/_app.py:55-59`
   - **Figure:** `18/18` `platform.log()` calls record `module` in SQLite, but `0` of those module names are rendered in Settings › Event log.
   - **Severity:** low
   - **Suggested fix:** Show `e.module` in `settings/log.html` (e.g., alongside `What`, or as a subtle label) so failed events immediately identify which module failed; optionally add an unhandled-exception handler in `web/_app.py` that logs unexpected 500 errors to `platform.log(..., "web")` before re-raising.

6. **`science/api.py` lacks `__all__` (92 exports) and `sync/api.py` (143 lines) carries implementation logic**
   - **Location:** `cyclotron/science/api.py:1-96`, `cyclotron/sync/api.py:1-143`
   - **Figure:** `14/15` modules define `__all__` (1–27 exports); `science/api.py` has 92 exports and no `__all__`. `sync/api.py` is 143 lines (95% of the 150-line house limit), versus median 46 lines for the other 14 `api.py` files.
   - **Severity:** low
   - **Suggested fix:** Add `__all__` to `science/api.py` (and prune any internal helpers not used outside `science`), and move scheduling helpers (`_ago`, `_health`, `_guarded`, `tick`) from `sync/api.py` into `sync/_work.py` or `sync/_runs.py` so `sync/api.py` is a thin facade like the other modules.

7. **File-size check scope vs documented claim (`tests/fit_samples.py` at 685 lines)**
   - **Location:** `tests/test_file_sizes.py:5-15`, `tests/fit_samples.py:1-685`
   - **Figure:** `tests/fit_samples.py` is 685 lines (2.28× the 300-line house rule); `tests/test_file_sizes.py` checks `cyclotron/**/*.py` only, not `tests/` or `templates/`.
   - **Severity:** low
   - **Suggested fix:** Either state explicitly in `tests/test_file_sizes.py` (and docs) that the 300-line house rule applies to `cyclotron/` package code (exempting binary FIT test fixtures), or extend the test to cover `cyclotron/web/templates/*.html` as well.

8. **Technical design doc (`docs/d3/technical-design.md`) drift on `/signup`, onboarding form, and "What the coach saw"**
   - **Location:** `docs/d3/technical-design.md:288-289,308-309,421-422` vs `cyclotron/web/_auth.py:50-76`, `cyclotron/web/_profile.py:1-147`, `cyclotron/web/templates/saw.html:1-7`
   - **Figure:** 3 documented behaviours in D3 no longer match the implemented app (`saw.html` also omits readable sections, raw-text toggle, and call token counts described in D3 §7.2).
   - **Severity:** low
   - **Suggested fix:** Update D3 §4 and §5 to match the agreed post-test changes (auto-closing `/signup`, plain profile form instead of onboarding chat). For `saw.html`, either implement the readable sections + token count view described in D3 §7.2 or confirm with the owner whether keeping raw-only `<pre>` is an intentional **scope cut**.

9. **Dense `# fmt: skip` single-line expressions near the 300-line ceiling**
   - **Location:** e.g. `cyclotron/science/_ride_parts.py` (298 lines), `cyclotron/web/_home.py:95-109`, `cyclotron/web/_profile.py:45-112`, `cyclotron/web/_activity.py:64-69`
   - **Figure:** 3 production files sit at 294–298 lines; `web/_profile.py:sections()` and `flat()` score CC **25** and **28** (rank D).
   - **Severity:** low
   - **Suggested fix:** Don't compress multi-key dicts onto single `# fmt: skip` lines solely to stay under 300 lines; if a file naturally exceeds 300 lines when cleanly formatted, split it by responsibility instead.

---

## Commands Run

```powershell
# Checkout and pull target branch
git fetch origin
git checkout claude/project-thread-rtr81y
git pull origin claude/project-thread-rtr81y

# Create isolated venv outside the repo with requirements-dev.txt + radon
py -3.12 -m venv <scratch>/venv
<scratch>/venv/Scripts/pip.exe install -r cyclotron-coach/requirements-dev.txt radon

# Run test suite, import-linter, ruff, and radon cyclomatic complexity
pytest -q
lint-imports
ruff check .
radon cc -s -a -n C cyclotron
radon cc -s -a cyclotron | Select-Object -Last 10
pytest --collect-only -q

# Inspect commits and diffs for Claims 5, 11, and 13
git log -n 15 --oneline
git diff --stat 34991d1 1a7135b
git diff 34991d1 1a7135b -- cyclotron/web/_activity.py cyclotron/web/_chart.py cyclotron/web/_common.py cyclotron/web/_numbers.py cyclotron/web/_profile.py cyclotron/web/_rider.py cyclotron/web/_sections.py cyclotron/web/_settings.py cyclotron/web/tests/ docs/d4/screens.md
git show --stat 9fc487c
git show 9fc487c -- cyclotron/ pyproject.toml
git log --all --stat -- cyclotron/web/_more.py
git show 1a7135b:cyclotron/web/templates/activities.html

# Compare v2 files against v1 commit 1237691 (v1.1.1)
git -C ../CycloTron show 1237691:app/static/style.css   # diffed against cyclotron/web/static/style.css
git -C ../CycloTron show 1237691:app/icons.py           # diffed against cyclotron/web/_icons.py
git -C ../CycloTron show 1237691:app/templates/_form.html
git -C ../CycloTron show 1237691:app/report_chart.py

# Static AST / regex scans (file sizes, functions > 50 lines, fan-in/fan-out,
# cycles, api.py exports, private imports, SQL table access, log calls, pure-function counts)
py -3.12 <scratch>/measure.py
Select-String -Path cyclotron\*\*.py, cyclotron\web\templates\*.html, cyclotron\web\templates\settings\*.html -Pattern "off_day|off-day|off day|keep_label" -CaseSensitive:$false
Select-String -Path cyclotron\*\*.py -Pattern "POWER_PERCENTS|HR_PERCENTS|0\.55|0\.75|0\.90|1\.05|1\.20|1\.50|lr_balance|0x3FFF|0\.95|EFTP|TWENTY_MIN"
Select-String -Path cyclotron\*\tests\*.py, tests\*.py -Pattern "http|api\.anthropic|garmin\.com|requests\.|urllib|socket|monkeypatch"
```
