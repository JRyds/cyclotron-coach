# Modularity and claims check report (CycloTron Coach 2.0.3)

Independent maintainability review against ISO/IEC 25010:2023 (with ISO/IEC 25023-style counts and ratios) and code-level verification of the 13 claims in `docs/reviews/modularity-check.md`, checked at commit `9fc487c` (head of `claude/project-thread-rtr81y`, compared against v1 `JRyds/cyclotron` at commit `1237691`). No application code was modified.

---

## Claims that are false or partly true

None of the 13 claims is completely **false**. Three are **partly true**:

1. **Claim 3 (300-line house limit)**: Every `.py` file inside `cyclotron/` is ≤ 300 lines (max 298) and every HTML template is ≤ 100 lines, **but** `tests/fit_samples.py` is 685 lines and `tests/test_file_sizes.py` checks only `cyclotron/**/*.py` (neither `tests/` nor templates).
2. **Claim 6 (v2 page layouts follow v1 after `1a7135b`)**: Settings (`sections.html`, `_form.html`, `settings/*.html`), figure history (`history.html`/`_history_body.html`), and Activities (as of 2.0.3, though at `1a7135b` itself it lacked the sport filter bar and per-sport columns) follow v1 closely; **however**, the activity page (`activity.html` vs v1 `activity_page.html`), coach chat (`coach.html` vs v1 `coach_messages.html`), Home (`home.html` drops v1's collapsible "At a Glance" / "In Focus" sparkline structure), and `saw.html` (no v1 equivalent) do not match v1's layout.
3. **Claim 7 (intent selector & six tests from `science/_protocols.py`)**: "What did you set out to do?" and data-driven `analysis.kind()` for trends, heart-rate check, comparable rides, and typical rides are all true, **but** `science/_protocols.py` only defines **4** test protocols (`from_20min`, `from_8min`, `from_ramp`, `from_progression`); `test_cp` is in `science/_cp.py` and `test_5min` is not in `_protocols.py`.

---

## Part 2: Verification of Claude's claims

| # | Claim (short) | Verdict | Evidence (files, lines, commands) |
|---|---|---|---|
| 1 | Modules only use each other through `api.py`; `lint-imports` reports 6 contracts kept, 0 broken | **true** | `lint-imports` output: `Analyzed 209 files, 613 dependencies. ... Contracts: 6 kept, 0 broken.` Independent AST scan of all `.py` files in `cyclotron/` (prod and tests) found `0` cross-module imports of `cyclotron.<mod>._*` and `0` `from ..` parent imports. |
| 2 | Each module owns its own tables and no module reads another module's tables (`tests/test_tables.py`) | **true** | All 4 tests in `tests/test_tables.py` pass (`pytest -q tests/test_tables.py`). Manual inspection of all 13 `cyclotron/*/migrations/*.sql` files confirms every `CREATE TABLE` uses the `<module>_<name>` prefix; no Python file references another module's table. |
| 3 | No Python file or template is over 300 lines (`tests/test_file_sizes.py`) | **partly true** | Under `cyclotron/`, max `.py` is `cyclotron/science/_ride_parts.py` (298 lines), max `api.py` is `cyclotron/sync/api.py` (143 lines), and max template is `cyclotron/web/templates/home.html` (100 lines). However, `tests/fit_samples.py` is **685 lines**, and `tests/test_file_sizes.py:5-15` only scans `cyclotron/**/*.py` (excluding `tests/`, `tools/`, and `.html` templates). (`cyclotron/web/static/style.css` is 1,141 lines, inherited from v1.) |
| 4 | `pytest -q` passes with 235 tests | **true** | `pytest -q` exited 0: `235 passed, 1 warning in 64.15s`. |
| 5 | Commit `1a7135b` changed only markup/layout/styles plus Settings split into sections, dots on step charts, and "Coach note"/"Coach asked"; no saving, calculation or coaching logic changed | **true** | `git diff 34991d1 1a7135b` touches only `cyclotron/web/*`, `docs/d4/screens.md`, and `docs/reviews/modularity-check.md` (added by intermediate commit `0eda0ad`). Outside templates, CSS, `_icons.py`, and `_sections.py`, the only Python changes are `_activity.py:31` (`"Coach note"` / `"Coach asked"`), `_chart.py:89` (removed `steps or` so step charts emit dots), `_common.py` (date filters & icon globals), and Settings routes/post-save redirects (`_settings.py`, `_numbers.py`, `_profile.py`, `_rider.py`). Zero saving, calculation, or coaching logic changed. |
| 6 | After `1a7135b`, each v2 page takes its structure from the equivalent v1 page (name any that do not) | **partly true** | `sections.html`, `_form.html`, `settings/*.html`, and `history.html`/`_history_body.html` follow v1 closely; `activities.html` matches v1 as of 2.0.3 (at `1a7135b` itself it lacked v1's sport filter bar and per-sport columns, showing only Time and NP). Pages that do **not** follow v1's layout: **`activity.html`** (v1 `activity_page.html` puts map, chart, and 7 detail tabs in `.page-main` and Coach notes/Log/Devices in `.page-side`; v2 drops all of v1's left column, moves Coach notes to `.page-main` and Your log to `.page-side`, and shows only 3 headline figures), **`coach.html`** (v1 `coach_messages.html` is a read-only unread/earlier `<details class="msg">` accordion list; v2 is a two-way chat using `.gcard`/`.activity-row` + `.panel.coach-notes`), **`home.html`** (uses v1 card classes but drops v1's collapsible "At a Glance" / "In Focus" `.focus-cols` sparkline sections for flat `.card-grid` sections), and **`saw.html`** (no v1 equivalent; plain `<pre>` dump). |
| 7 | Ride label replaced by "What did you set out to do?" (Unstructured, Easy, Steady, Hard, Test) with all six tests from `science/_protocols.py`; trends, HR check, comparable rides and typical rides use `analysis` kind | **partly true** | `activities/_input.py:12-27` and `web/templates/_intent.html:4-20` implement the 4 intents + Test (6 options). Trends (`trends/_history.py:63`), HR check (`analysis/_hr_check.py:55`), comparable rides (`coach/_parts.py:87-93`), and typical rides (`dataprofile/_rides.py:23`, `dataprofile/_parts.py:84`) all use `analysis.kind()`, not the athlete's answer. **However**, `science/_protocols.py` only defines **4** FTP protocols (`from_20min`, `from_8min`, `from_ramp`, `from_progression`); `test_cp` is in `science/_cp.py` (line 3 of `_protocols.py` explicitly notes this) and `test_5min` is not in `_protocols.py`. |
| 8 | Off-day box gone, every ride counts in trends, HR question answer sent to coach as a note in its package | **true** | `activities/migrations/0002_intent.sql:18` drops `off_day`; grep confirms zero UI or query references remain. `trends/_history.py:45-68` includes every non-hidden, non-error activity. `web/templates/activity.html:48-51` posts to `activities.answer_check()` (`activities/_input.py:103-109`), which `coach/_package.py:54-60,134` puts in `log.hr_check.athlete_said`. |
| 9 | Settings > Your numbers applies from today, earlier rides keep their figures, trends are worked out again afterwards | **true** | `web/_numbers.py:72-92` saves FTP/max HR/set HR with `valid_from = today` (athlete's local date) and calls `sync.on_values_changed(me["id"], today)` (`sync/api.py:100-108`), which calls `analysis.reprocess_from(athlete_id, today)` (leaving rides before `today` untouched) and `_work.refresh_after(athlete_id, today)` (`trends.refresh_from` + `dataprofile.refresh`). *(See Finding 2 regarding lock contention if a sync is already running.)* |
| 10 | `activities/migrations/0002_intent.sql` maps old labels as stated; tests unchanged | **true** | `cyclotron/activities/migrations/0002_intent.sql:9-16` maps `endurance -> steady`; `tempo, sweet_spot, threshold, vo2max, anaerobic -> hard`; `group, gran_fondo, brevet, commute -> unstructured`; `easy -> easy`; `ELSE label` (leaving `test_*` unchanged). Verified by `cyclotron/activities/tests/test_store.py:106-132`. |
| 11 | `web/_more.py` split by page; `_chart.py` and `chart.js` written fresh; files from v1 are `_icons.py` (stated in docstring), `_form.html`, and `style.css` (v1 unchanged + v2 additions at end) | **true** | `web/_more.py` was removed in `34991d1` and split into `_history.py`, `_numbers.py`, `_rider.py`, `_coach_chat.py`, `_settings.py`. `_chart.py` (91 lines vs v1 `report_chart.py` 188 lines) and `chart.js` (51 lines vs v1 `cardchart.js` 70 lines) are rewritten simpler v2 implementations (with `nice_ticks` at `_chart.py:25-36` and event handlers at `chart.js:37-48` modeled on v1 and credited in comments). Against v1 at `1237691`: `_icons.py` matches `app/icons.py` except its 2-line docstring attributing v1; `_form.html` is byte-identical; `style.css` lines 1–1106 have `0` diffs from v1, with 35 lines of v2 additions at lines 1107–1141. *(Static `favicon.svg` and `fonts/*` are also carried from v1.)* |
| 12 | All 8 agreed 2.0.2 items are built | **true** | All verified in code/templates: (1) chart with axes & cursor pop-out (`_chart.py`, `chart.js`, `_history_body.html:15-26`); (2) Your numbers with zones & Garmin copy prompt (`_numbers.py`, `settings/numbers.html:29-40`); (3) read-only rider profile (`_rider.py`, `settings/rider.html:1-62`); (4) one help line per coach setting, intensity mix & ERG (`_common.py:28-37`, `settings/coach.html:5`, `settings/profile.html:17,28,59-61`); (5) Home sync line + Garmin/sync-error/missing-numbers/storage warnings (`_home.py:51-59`, `home.html:11-16`); (6) uncapped bikes/injuries/goals/other activities (`_profile.py:27-30,110-112`, `athletes/_profile_models.py:59,88,102,138`); (7) Garmin & Anthropic key help + Anthropic "Test key" button (`settings/garmin.html:5-6`, `settings/anthropic.html:3-4,12-15`, `_settings.py:98-104`); (8) version in Settings (`sections.html:9`, `platform/api.py:13`). |
| 13 | Version 2.0.3 (`9fc487c`): Activities as v1's list, Home "Last night" + same latest 5 rows, figure history pop-out (outside tap/close/Esc/Back) + `/history` kept, sticky topbar, nothing else changed in what pages do | **true** | `git show 9fc487c` confirms: `web/_rows.py:10-23,61-69` matches v1's sport filter and per-sport figures (without Garmin Calories) with coaching state in `.act-sub`; `home.html:29,98` and `_home.py:24,107` use "Last night" and `_act_rows.html` (last 5); `data-pop` is on all clickable Home cards (`home.html:32-74`), Your numbers History links (`settings/numbers.html:9,15,27`), and See also/period links (`_history_body.html:6,30`); `static/popout.js` handles outside tap (`:51`), close button (`:52`), Esc (`:26`), and Back (`:57,68`); `/history/{key}` still renders `history.html` when `part=0` (`_history.py:110`); `style.css:1131-1132` pins `.topbar` (`position: sticky`) and `.drawer` (`position: fixed`). Only other changes are `activities/_store.py:181-189` (joining `avg_hr`/`work_s` for list rows), responsive `.head-periods` wrap on Home, version bump `2.0.3`, tests, and check doc. |

---

## Part 1: ISO/IEC 25010:2023 Maintainability summary

| Sub-characteristic | Score (1–5) | Key measured figures |
|---|---|---|
| **Modularity** | **5** | 15 modules; `0` private-module bypasses; `6/6` `import-linter` contracts kept (209 files, 613 deps); `0` module import cycles; `0` cross-module SQL references; `api.py` 5–143 lines (1–27 exports for 14 modules; `science/api.py` has 92 exports, no `__all__`). |
| **Reusability** | **4** | `science` (17 private files) & `fit` (3 private files) have `0` upward/internal module deps; however, 5 concrete logic duplications exist across modules (95% FTP ×3, CP formula ×2, half-up `dec()`/duration/km in `web`, `data_writable()` in `_app.py`, `turning_points()` ×2 in `science`). |
| **Analysability** | **4** | `0` `.py` files > 300 lines in `cyclotron/` (max 298), `0` templates > 100 lines, `1` test helper > 300 (`tests/fit_samples.py`: 685), `style.css`: 1,141; `4` prod functions > 50 lines (max 90); radon mean CC **A (4.51)** all / **A (4.92)** prod, with `2` F-rated (CC 45, 43) and `11` D-rated prod functions; `15/15` `platform.log` calls tag `module`, but `settings/log.html` hides it. |
| **Modifiability** | **4** | Add figure to Home: **1 module, 2–3 prod files** (existing) or **3–4 modules, 5–8 files** (new); Change FTP zone %: **1–2 modules, 1–2 prod files** (`science/_zones.py` single source of truth); Add Garmin health type: **2 modules, 3 prod files** (fetch+store; `sync` loops dynamically). |
| **Testability** | **4** | `235/235` tests pass (`pytest -q`, 64.15 s); `0/15` modules have no tests (`1`–`91` tests/module); `0/235` tests need network, Garmin, or Anthropic accounts. Thin coverage in `settings` (1), `health` (2), `garmin` (4); `tests/test_annex_constants.py` omits `web`. |

---

## Part 1: Detailed measurements and verdict

### Plain verdict

**Does this code base follow modular design?**
**Yes — convincingly.** Across 15 packages, the layer DAG, `api.py`-only interface rule, external-library isolation (`garmin_personal_api`, `garmin_fit_sdk`, `anthropic`, `fastapi`), and per-module SQLite table ownership are all mechanically enforced and 100% clean. Every athlete query carries `athlete_id`, and `science` and `fit` sit at the bottom with zero dependencies on anything above them.

**Where does it fall short?**
1. **Logic leaks & duplication at the seams**: `athletes/_values.py` duplicates two `science` formulas (95% 20-min FTP and two-point CP/W′); `trends/_days.py` defines `EFTP_FACTOR = 0.95` a third time; `web/_rows.py` and `web/_common.py` re-implement half-up rounding, duration, speed, pace, and km formatting (with `_common.py:figure()` falling back to banker's rounding, contradicting `science/_rounding.py`); `web/_app.py` duplicates `platform.data_writable()`.
2. **Complexity hotspots**: two F-rated functions (`athletes/_coach_profile.py:clean` at CC 45 / 90 lines and `analysis/_cycling.py:figures` at CC 43 / 65 lines) and 11 D-rated production functions.
3. **Design-vs-code drift against `docs/d3/technical-design.md`**:
   - D3 §4 states *"There is no sign-up page or route"*, but `cyclotron/web/_auth.py` exposes `/signup` (open until 2 accounts exist and reopenable in Settings).
   - D3 §7.2 states *"What the coach saw: each coach message links to its stored package in readable sections, with a raw-text toggle and that call's token counts"*, but `cyclotron/web/templates/saw.html` only renders a single raw `<pre>` block with no sections and no token counts.
   - D3 §1.5 states `tests/test_annex_constants.py` `BUILT` *"holds all 15 at release 2.0"*, but `"web"` is omitted (14 of 15).
4. **Silent drop on concurrent values-change**: `sync.on_values_changed()` runs under a non-blocking lock in a daemon thread and silently drops reprocessing/trends refresh if a sync is already active.

**Is `cyclotron/web/` split into pages with clear jobs, or is it a dump?**
**Split into pages with clear jobs — not a dump.** It consists of 17 small Python files (6–158 lines, median 91 lines): `_app.py` (wiring/healthz/errors), `_common.py` (render/CSRF/filters), `_auth.py` (login/signup), `_setup.py` (first-login setup), `_home.py` (Home & sync), `_activity.py` (activities & coaching), `_rows.py` (shared list rows), `_history.py` (figure history), `_chart.py` (SVG chart), `_coach_chat.py` (general chat), `_sections.py` (Settings shell), `_settings.py` (coach/garmin/log/anthropic), `_numbers.py` (Your numbers & zones), `_profile.py` (coach profile form), `_rider.py` (read-only data profile), `_icons.py` (SVG icons), and `api.py` (6 lines, exporting `create_app`). Domain work is consistently delegated through lower modules' `api.py`, aside from the small formatting/speed-pace leaks noted in Findings 3 and 4.

---

### 1. Modularity figures

- **Cross-module private imports**: `0` in production code, `0` in test code (AST scan + `lint-imports`).
- **Import-linter contracts**: `6 kept, 0 broken` across `209 files, 613 dependencies`.
- **Module cycles**: `0`.
- **Cross-module SQL table references**: `0` (`tests/test_tables.py` + manual migration review).

| Module | Fan-out | Depends on | Fan-in | Used by | `api.py` lines | Exported names | Has `__all__` |
|---|---:|---|---:|---|---:|---:|:---:|
| `accounts` | 1 | `platform` | 1 | `web` | 37 | 13 | Yes |
| `activities` | 2 | `fit`, `platform` | 6 | `analysis`, `coach`, `dataprofile`, `sync`, `trends`, `web` | 48 | 19 | Yes |
| `analysis` | 6 | `activities`, `athletes`, `fit`, `health`, `platform`, `science` | 5 | `coach`, `dataprofile`, `sync`, `trends`, `web` | 69 | 11 | Yes |
| `athletes` | 2 | `platform`, `science` | 6 | `analysis`, `coach`, `dataprofile`, `sync`, `trends`, `web` | 80 | 27 | Yes |
| `coach` | 9 | `activities`, `analysis`, `athletes`, `dataprofile`, `health`, `platform`, `science`, `settings`, `trends` | 1 | `web` | 41 | 20 | Yes |
| `dataprofile` | 7 | `activities`, `analysis`, `athletes`, `health`, `platform`, `science`, `trends` | 3 | `coach`, `sync`, `web` | 67 | 4 | Yes |
| `fit` | 0 | — | 2 | `activities`, `analysis` | 19 | 6 | Yes |
| `garmin` | 1 | `platform` | 2 | `sync`, `web` | 49 | 12 | Yes |
| `health` | 1 | `platform` | 6 | `analysis`, `coach`, `dataprofile`, `sync`, `trends`, `web` | 5 | 5 | Yes |
| `platform` | 0 | — | 12 | all except `fit`, `science` | 44 | 17 | Yes |
| `science` | 0 | — | 6 | `analysis`, `athletes`, `coach`, `dataprofile`, `trends`, `web` | 96 | 92 | No |
| `settings` | 1 | `platform` | 2 | `coach`, `web` | 9 | 3 | Yes |
| `sync` | 8 | `activities`, `analysis`, `athletes`, `dataprofile`, `garmin`, `health`, `platform`, `trends` | 1 | `web` | 143 | 8 | Yes |
| `trends` | 6 | `activities`, `analysis`, `athletes`, `health`, `platform`, `science` | 4 | `coach`, `dataprofile`, `sync`, `web` | 46 | 11 | Yes |
| `web` | 13 | all except `fit` | 0 | — | 6 | 1 | Yes |

### 2. Reusability figures

- **Pure bottom-layer modules**:
  - `science`: `0` internal module dependencies; external imports limited to stdlib (`dataclasses`, `datetime`, `decimal`, `math`, `statistics`) + `numpy`; no DB or file I/O; reused by `6` modules.
  - `fit`: `0` internal module dependencies; external imports limited to stdlib + `garmin_fit_sdk`; no DB tables; reused by `2` modules.
- **Duplicated logic across/within modules**: `5` distinct cases (detailed in Findings 3, 4, 8, 9).

### 3. Analysability figures

- **Largest 10 Python files (entire repository)**:
  1. `tests/fit_samples.py` — **685 lines** *(only `.py` file > 300 lines)*
  2. `cyclotron/science/_ride_parts.py` — 298 lines
  3. `cyclotron/athletes/_coach_profile.py` — 295 lines
  4. `cyclotron/science/_sections.py` — 294 lines
  5. `tools/traceability.py` — 282 lines
  6. `cyclotron/fit/_read.py` — 257 lines
  7. `cyclotron/garmin/_fetch.py` — 248 lines
  8. `cyclotron/activities/_store.py` — 236 lines
  9. `cyclotron/coach/tests/test_coach.py` — 228 lines
  10. `cyclotron/science/_timeline.py` — 217 lines
- **Largest HTML templates**: `home.html` (100), `activity.html` (98), `settings/profile.html` (65), `settings/rider.html` (62), `base.html` (59). Count > 300: `0`.
- **Static assets > 300 lines**: `cyclotron/web/static/style.css` (1,141 lines; v1 stylesheet + 35 v2 lines).
- **Production functions > 50 lines (count: 4)**:
  - `cyclotron/athletes/_coach_profile.py:101-190` `clean()` — **90 lines**
  - `cyclotron/analysis/_cycling.py:16-80` `figures()` — **65 lines**
  - `cyclotron/activities/_store.py:71-123` `add_from_fit()` — **53 lines**
  - `cyclotron/coach/_package.py:102-152` `activity_package()` — **51 lines**
- **Cyclomatic complexity (`radon cc -s -a cyclotron`)**:
  - All `cyclotron/`: `902` blocks, mean **A (4.51)**.
  - Production only (`-e "*/tests/*"`): `639` blocks, mean **A (4.92)**.
  - Rank F (> 40): `2` blocks — `athletes/_coach_profile.py:101 clean()` (**F 45**), `analysis/_cycling.py:16 figures()` (**F 43**).
  - Rank D (21–30): `11` prod blocks (`analysis/_session.py:load` 28, `web/_profile.py:flat` 28, `trends/_history.py:load` 27, `web/_profile.py:sections` 25, `fit/_read.py:value_for` 22, `science/_execution.py:scored` 22, `coach/_checks.py:action` 21, `coach/_history.py:history` 21, `coach/_view.py:needs_you` 21, `science/_ride_parts.py:efforts` 21, `web/_history.py:history` 21).
  - Rank C (11–20): `55` prod blocks (`+2` in tests).
- **Logs & error messages**: `platform_events` has a `module TEXT NOT NULL` column, and all `15/15` `platform.log()` calls across 8 modules pass the module name. However, `platform.log()` defaults `module=""`, `web/templates/settings/log.html` does not show the `module` column, most raised exceptions do not name the module, and `fit/_names.py:120` still cites a non-existent v1 path (`app/fit_schema.UNIT_SUFFIX`).

### 4. Modifiability figures (3 realistic changes)

| Realistic change | Modules touched | Production files touched | Test files | Notes |
|---|---:|---:|---:|---|
| 1. Add a new figure to Home *(already stored in `trends`/`dataprofile`)* | **1** (`web`) | **2–3** (`_home.py`, `home.html`, + `_history.py` if pop-out) | 1 | Clean presentation-only edit. |
| 1b. Add a new figure to Home *(brand-new calculation + storage)* | **3–4** (`science`, `analysis`/`trends`, `web`) | **5–8** | 2–3 | Follows layer boundaries cleanly. |
| 2. Change FTP zone percentages | **1** (`science`) *(**2** if bumping `PROCESSING_VERSION`)* | **1** (`science/_zones.py`) *(**2** with `analysis/_process.py`)* | 2 (`test_zones.py`, `test_annex_constants.py`) | Single source of truth; every caller reads `science.POWER_PERCENTS` / `power_range`. |
| 3. Add a new Garmin daily health type *(fetch + typed storage)* | **2** (`garmin`, `health`) | **3** (`garmin/_fetch.py`, `health/migrations/0002_*.sql`, `health/_days.py`) | 2 (`test_fetch.py`, `test_days.py`) | `sync/_work.py:65` iterates `garmin.HEALTH_KINDS` dynamically, so `sync` needs 0 edits. Surfacing in trends/coach/Home adds 2–3 modules (~5–7 files). |

### 5. Testability figures

- **Total tests**: `235` (`pytest -q` passes: `235 passed, 1 warning in 64.15s`).
- **Tests per module**: `science` 91, `analysis` 19, `trends` 19, `web` 16, `athletes` 15, `coach` 13, `activities` 12, `fit` 11, `platform` 11, top-level `tests/` 6, `accounts` 5, `dataprofile` 5, `sync` 5, `garmin` 4, `health` 2, `settings` 1.
- **Modules with 0 tests**: `0 / 15`.
- **Tests needing network, Garmin, or Anthropic accounts**: `0 / 235` (all external clients are monkeypatched; FastAPI runs via in-process `TestClient`).

---

## Numbered findings

1. **Two F-rated complexity hotspots (> 40 CC and > 50 lines)** — **medium**
   - **Location**: `cyclotron/athletes/_coach_profile.py:101-190` (`clean()`), `cyclotron/analysis/_cycling.py:16-80` (`figures()`)
   - **Figure**: CC `45` / `90` lines and CC `43` / `65` lines (against prod mean CC `4.92`).
   - **Suggested fix**: Split `clean()` into per-section normaliser functions dispatched by a dict keyed by section name; split `figures()` into focused helpers (core metrics/zones, efforts/CP/W′, aerobic/durability).

2. **Silent drop when saving Your numbers during an active sync** — **medium**
   - **Location**: `cyclotron/sync/api.py:62-70,100-108` (`on_values_changed()`), called from `cyclotron/web/_numbers.py:92`
   - **Figure**: `1` call path where `_guarded()` uses `lock.acquire(blocking=False)` and returns `False` without retry or queueing if a sync holds the per-athlete lock.
   - **Suggested fix**: Have `on_values_changed()` block on the per-athlete lock inside its background thread (or record a pending `reprocess_from` date in `sync_state` picked up after the running sync finishes) so a saved FTP/max HR/set HR change is never silently skipped.

3. **Sports-science formulas duplicated outside `science`** — **medium**
   - **Location**: `cyclotron/athletes/_values.py:129-141` (`from_test`, `critical_power`), `cyclotron/trends/_days.py:21,40-45` (`EFTP_FACTOR`, `estimated_ftp`), vs `cyclotron/science/_protocols.py:6,17-18` and `cyclotron/science/_cp.py:18-31`
   - **Figure**: `3` definitions of the 0.95 20-min FTP factor (with inconsistent rounding: `round()` in `science`/`athletes` vs `science.whole()` in `trends`) and `2` implementations of the two-point CP/W′ formula.
   - **Suggested fix**: Delegate `athletes._values.from_test()` to `science.from_20min()` (or `science.whole`), `athletes._values.critical_power()` to `science.fit([(300, p5), (1200, p20)])`, and `trends._days.estimated_ftp()` to `science`'s constant/function so each formula has one home.

4. **Display rounding and formatting duplicated in `web` with banker's rounding drift** — **medium**
   - **Location**: `cyclotron/web/_rows.py:26-28,49-51` (`dec`, speed/pace), `cyclotron/web/_common.py:116-127,158` (`duration`, `figure`, `km`), `cyclotron/web/_home.py:46` & `cyclotron/web/_history.py:43` (`round(value / scale, 1)`), vs `cyclotron/science/_rounding.py:11-78`
   - **Figure**: `4` formatting/rounding functions re-implemented in `web`; `web/_common.py:124-127` uses Python banker's rounding (`f"{value:.{places}f}"` / `round()`), contradicting `science/_rounding.py:1-3`'s half-up rule.
   - **Suggested fix**: Import `science.dec`, `science.clock`, `science.km`, and `science.rounded` in `web/_common.py` and `web/_rows.py` instead of re-implementing them; centralise morning-reading scaling in one helper.

5. **"What the coach saw" omits structured sections and token counts promised in D3** — **medium**
   - **Location**: `cyclotron/web/templates/saw.html:1-7`, `cyclotron/web/_activity.py:147-153` vs `docs/d3/technical-design.md:421-422`
   - **Figure**: `0` readable sections and `0` token counts shown (D3 §7.2 specifies readable sections, a raw-text toggle, and that call's token counts).
   - **Suggested fix**: Render `package.sections` (stored in `coach_packages.sections_json`) as readable sections with a raw-text toggle and show the matching `coach_calls` token counts, or update D3 §7.2 if the owner prefers the plain raw view *(scope cut if intentionally simplified — owner decides)*.

6. **House size-check test misses `tests/fit_samples.py` (685 lines) and templates** — **low**
   - **Location**: `tests/test_file_sizes.py:5-15`, `tests/fit_samples.py:1-685`
   - **Figure**: `1` Python file over 300 lines (`685` lines, 2.28× limit) outside `test_file_sizes.py`'s scan root (`cyclotron/`).
   - **Suggested fix**: Either split `tests/fit_samples.py` by sport/scenario or explicitly document that `test_file_sizes.py` covers `cyclotron/` only; optionally add `.html` templates to `test_file_sizes.py` if the house limit is meant to cover them.

7. **`tests/test_annex_constants.py` omits `web` from `BUILT`** — **low**
   - **Location**: `tests/test_annex_constants.py:13-28`
   - **Figure**: `14 / 15` modules listed in `BUILT` despite docstring claiming *"holds all 15 at release 2.0"*.
   - **Suggested fix**: Add `"web"` to `BUILT` (and document any intentional differences in `DIFFERENT`).

8. **Duplicate `data_writable()` probe and unused `safe_local_path()` in `web`** — **low**
   - **Location**: `cyclotron/web/_app.py:42-48` (duplicates `cyclotron/platform/_paths.py:33-41`); `cyclotron/web/_common.py:106-110` (`safe_local_path`, `0` callers) vs `cyclotron/web/_activity.py:144` (inline partial check missing backslash guard)
   - **Figure**: `2` exact/partial helper duplicates inside `web`.
   - **Suggested fix**: Call `platform.data_writable()` in `healthz()` and call `safe_local_path(back)` in `_activity.py:decide()`.

9. **Duplicate hysteresis `turning_points()` inside `science`** — **low**
   - **Location**: `cyclotron/science/_climbs.py:16-49` vs `cyclotron/science/_sections.py:68-93`
   - **Figure**: `2` separate implementations (34 and 26 lines, CC 17 and 16) of elevation turning-point detection.
   - **Suggested fix**: Parameterise a shared helper by hysteresis threshold if their edge-case behaviour on plateaus/endpoints can be unified without breaking ported v1 tests.

10. **Stale v1 path in error message and hidden `module` column in Settings log** — **low**
    - **Location**: `cyclotron/fit/_names.py:120` (`"app/fit_schema.UNIT_SUFFIX"`), `cyclotron/web/templates/settings/log.html:5-7`, `cyclotron/platform/_events.py:9` (`module: str = ""`)
    - **Figure**: `1` stale v1 reference in an exception message; `0 / 4` columns in `settings/log.html` display `e.module` even though `15 / 15` `platform.log()` calls record it.
    - **Suggested fix**: Update `fit/_names.py:120` to name `cyclotron.fit._names.UNIT_SUFFIX`; optionally show `e.module` in the Event log for admins (or make `module` a required argument on `platform.log()`).

11. **D3 §4 vs implementation on `/signup`, plus `test_progression` absent from `dataprofile.TEST_SECONDS`** — **low**
    - **Location**: `cyclotron/web/_auth.py:50-76` vs `docs/d3/technical-design.md:288-289`; `cyclotron/dataprofile/_parts.py:14-15` vs `cyclotron/activities/_input.py:20-27`
    - **Figure**: `/signup` exists and stays open until 2 accounts are created (contradicting D3 §4's *"There is no sign-up page or route"*, though matching commit `09facbc` from JP's testing); `TEST_SECONDS` covers `5 / 6` tests (`test_progression` omitted).
    - **Suggested fix**: Update D3 §4 to match the agreed auto-closing 2-account sign-up rule; verify whether `test_progression` should map to a duration in `dataprofile/_parts.py:TEST_SECONDS` (or document why its variable duration is excluded).

12. **Proportion notes (large-team / public-product considerations — not defects for a 2-person home app)** — **info / not a defect**
    - `cyclotron/science/api.py` exports `92` names without `__all__` (fine as a pure math facade for a small home app; a large team would group or declare `__all__`).
    - `cyclotron/web/_activity.py:36-44` (`with_state`) queries `coach.thread()` and `analysis.bundle()` per activity row (N+1 queries — negligible for two athletes' SQLite history, would need batching at public scale).
    - `cyclotron/web/_app.py:34` sets `https_only=False` on session cookies (appropriate for local ZimaOS HTTP access; a public deployment would require HTTPS + `https_only=True`).
    - `cyclotron/web/templates/activities.html:18` resets the active `?sport=` filter when toggling `Show hidden activities` (minor UX roughness).

---

## Commands run

```powershell
# Branch check and pull
git status
git branch -a
git pull origin claude/project-thread-rtr81y
git log -n 15 --oneline

# Automated checks (run in an isolated scratch Python 3.12 venv with requirements-dev.txt + radon)
lint-imports
pytest -q
pytest --collect-only -q
ruff check
radon cc -s -a -n C cyclotron
radon cc -s -a -e "*/tests/*" -n D cyclotron
radon cc -s -a -e "*/tests/*" cyclotron
radon cc -s -a cyclotron

# Code, git history, and v1 (JRyds/cyclotron @ 1237691) comparisons
git diff --stat 34991d1 1a7135b
git log --oneline 34991d1..1a7135b
git show --stat 1a7135b
git diff 34991d1 1a7135b -- cyclotron/web/_activity.py cyclotron/web/_chart.py cyclotron/web/_common.py cyclotron/web/_numbers.py cyclotron/web/_profile.py cyclotron/web/_rider.py cyclotron/web/_sections.py cyclotron/web/_settings.py
git show --stat 9fc487c
git show 9fc487c -- cyclotron/activities/_store.py cyclotron/platform/api.py cyclotron/web/_activity.py cyclotron/web/_history.py cyclotron/web/_home.py cyclotron/web/static/chart.js cyclotron/web/static/style.css cyclotron/web/templates/base.html cyclotron/web/templates/home.html cyclotron/web/templates/settings/numbers.html
git show 1a7135b:cyclotron/web/templates/activities.html
git log --stat --follow -- cyclotron/web/_more.py
git -C ..\CycloTron show 1237691:app/sport_display.py
# Plus Python AST/difflib scripts measuring fan-in/fan-out, cycles, private imports,
# api.py exports, file sizes, functions > 50 lines, and exact v1@1237691 diffs for
# style.css, _icons.py, and _form.html.
```
