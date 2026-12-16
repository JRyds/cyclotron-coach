# CycloTron Coach technical design (D3)

10 Dec 2026 · draft for JP and an Antigravity check

Release 2.0 is designed in full. Releases 2.1 to 2.3 are designed as far as they decide the modules, tables and
tests. Binding inputs: the [v2 product brief](https://claude.ai/artifact/XHZw2KtvC6jcnUpFvEr9bT), the D2
methodology (`docs/d2/sports-science-reference.md`) and its annex of v1 rules (`docs/d2/v1-rules-carried.md`).
Facts are checked against v1's code (JRyds/cyclotron at commit 1237691), the libraries' source, or Anthropic's docs.
A number with no source is marked **Choice** with its reason; a fact that can only be checked later is marked
**Unknown** with when.

**Fixed (JP's must-haves):** Critical Power and W′ (tests and from rides), aerobic efficiency, durability, and effort
detection on any terrain beyond ClimbPro (low-grade hill repeats, flat efforts). Nothing in this design cuts or
narrows a feature of the brief, D2 or the annex.

**Traceability:** [`traceability.md`](traceability.md) maps every D2 rule and every annex row (19 Part B rows, 115
Part C rules, 488 Part D rows, 30 Part E cases) to the module that owns it and the test that proves it. The annex
part is generated from the annex by `tools/traceability.py`, so no row can be missed.

**Decided by JP (section 12):** the coach defaults to Opus 5.5; v1's screen-only figures (annex C.18) are left out.

---

## 1. Modular design

The app is one Python package, `cyclotron`, made of 15 modules in 2.0. Each module is a folder holding its own code,
its own tables (its own migrations) and its own tests. Other modules may import only its `api.py`. Every other file
in the folder starts with an underscore, which makes it private; import-linter enforces that.

```
cyclotron/
  analysis/
    api.py              the only file other modules may import
    _process.py         private code, any number of small files
    migrations/0001_analysis.sql
    tests/test_process.py
  ...
```

### 1.1 Module list

| Module | Release | Owns | Interface (`api.py`) gives |
| --- | --- | --- | --- |
| `platform` | 2.0 | The data folder, the SQLite connection, the migration runner, encryption, the event log, nightly backup | `connect()`, `migrate_all()`, `encrypt()`, `decrypt()`, `data_path()`, `log()`, `backup_if_due()` |
| `science` | 2.0 | Every D2 formula and every v1 calculation rule as pure functions, and fixed lists that modules on several layers need (the intensity mixes): ride data preparation, NP/IF/TSS/VI, zones, TRIMP and fitness/fatigue/form, best efforts, v1's three detectors, steady blocks, base and label, repeats, CP-model efforts and matches, CP fit and W′ balance, durability, EF and decoupling, sections and climbs, workout execution, VO2 max, half-up rounding. No database, no files | One function per figure, taking plain data and returning plain data |
| `fit` | 2.0 | Decoding a FIT file into plain data with Garmin's FIT SDK (annex C.1, E.2); from 2.3 also writing a workout FIT for `dispatch` (annex C.17.4). No tables | `read(path) -> ParsedActivity`; 2.3 adds `write_workout(steps) -> bytes` |
| `accounts` | 2.0 | Logins, password hashes, admin flag, v1's lock-out (5 failed logins, 15 minutes) | `create()`, `verify()`, `change_password()`, `reset()`, `disable()`, `is_admin()` |
| `settings` | 2.0 | Shared admin settings: the Anthropic key (encrypted), the coach model, efforts per call kind | `get()`, `set()`, `anthropic_key()` |
| `athletes` | 2.0 | Profile (name, time zone, sex, birth date, power meter, chest strap, ERG setting, spin-up, set HR override, intensity mix choice), dated values (FTP, max HR, weight, CP, W′ and the 5-min baseline) with method and source, test results as values tied to their activity (so `dataprofile` reads the last 6 tests here), weigh-ins as weight values with time, BMI and body composition, the coach profile (12 sections; its live figures such as watts at Z2 are filled in by `coach` from `trends` when a package is built) and coach settings (input level, detail, encouragement), entry limits | `profile()`, `values_on(athlete, day)`, `add_value()`, `coach_profile()`, `coach_settings()`, `settings_on(athlete, day)` |
| `garmin` | 2.0 | The Personal API key (encrypted) and its expiry warning, token cache, the Personal API calls and the kinds asked for (v1's `DAY_KINDS`, `RANGE_KINDS`, page size), every download and its status, raw responses kept whole. Only importer of `garmin_personal_api` | `check_key()`, `search_activities()`, `download_pending()`, `fetch_health(kinds, days)`, `status()` |
| `activities` | 2.0 | Activity records, sport mapping, the stored FIT parts and 1-second streams, Garmin's non-estimate figures (moving time, food, drink), what the athlete sets on an activity: what they set out to do (or the test), notes, RPE, feel, their answer to the heart-rate check, hide | `add_from_fit()`, `list()`, `get()`, `streams()`, `set_input()`, `hide()` |
| `health` | 2.0 | Typed daily readings: resting HR, overnight HRV, sleep hours, overnight average HR, overnight breathing rate, steps; stored only: sleep stages, SpO2, floors, daily highest HR | `save_day()`, `days(athlete, from, to)`, `missing()` |
| `analysis` | 2.0 | Processing each activity once with the values and settings in force that day, and storing its bundle: timeline and sections, figures, zones, TRIMP, efforts, sets, label, climbs, W′, EF, durability, execution, tag check, signals; best efforts, steady blocks and HR minutes kept for look-ups; CP from rides | `process(activity)`, `bundle(activity)`, `reprocess_from(athlete, day)`, `best_efforts()`, `hr_minutes()`, `cp_from_rides()` |
| `trends` | 2.0 | Day-by-day series: daily load, usual load, fitness/fatigue/form, recovery, sleep and weight markers, training breaks, intensity mix, watts at set HR, suggested set HR, fitness line, estimated FTP, aerobic trends | `refresh_from(athlete, day)`, `day(athlete, day)`, `series()`, `breaks()` |
| `dataprofile` | 2.0 | The athlete data profile (D2 section 13, nine parts) stored per day, read `as_of` an activity's day | `refresh(athlete)`, `as_of(athlete, day)` |
| `coach` | 2.0 | Coach threads, messages, note versions and staleness, the package each call was sent, reply checks, calls and token use, the coaching-methods text. Only importer of `anthropic` | `start(activity)`, `answer()`, `reply()`, `chat()`, `onboarding()`, `thread()`, `needs_you()` |
| `sync` | 2.0 | When things run: fetch on open or refresh, the morning health window, re-asking missed days, onboarding history, processing new activities, nightly backup | `on_open(athlete)`, `refresh(athlete)`, `start_background()`, `status()` |
| `web` | 2.0 | Pages and forms. Displays only; no figures or coaching logic. Only importer of FastAPI | the FastAPI app |
| `suggestions` | 2.1 | FTP, max HR and test suggestions from `analysis` signals and `trends`; test labels (20-minute and 5-minute tests); accept or decline; Garmin copy reminders | `refresh()`, `open()`, `accept()`, `dismiss()`, `set_test_label()` |
| `flags` | 2.1 | v1's nine flag rules, levels, weekly limit and repeat rules; finds flags and gives Home the app's own text. `coach` words a flag only when the athlete presses "Ask the coach" (D4), reading it through `flags.api` | `due(athlete)`, `record()`, `answer()` |
| `calendar` | 2.2 | Planned sessions (each with `source`, athlete or coach), workouts with targets as %, ride-to-session matching and intent copy, Unmatch, calendar notes, a record of each accepted plan change. Goals stay in `athletes` (the coach profile, field `by`); `calendar` only reads them. Phases and weeks are not stored in 2.2 (Milestone 3 decides). Interface: the function groups in `docs/drafts/m2-planned-sessions.md` section 10; D3's first names map as `current()` = `sessions()`, `propose()` not in 2.2, `accept()` added in Milestone 3, `match()` = `match()`, `match_by_hand()`, `unmatch()` | `sessions()`, `schedule()`, `move()`, `save_workout()`, `match()`, `unmatch()`, `changes()` (full list in the draft) |
| `dispatch` | 2.3 | python-garminconnect sign-in, v1's job queue to send, move and remove workouts, the Connect workout and schedule ids, reading the Connect calendar (dropped under the Intervals.icu route, JP 16 Dec: it cannot read the Garmin calendar). It finds what to send by comparing `calendar`'s session versions and its change record (`calendar_changes`) with what it last sent, so `calendar` never calls `dispatch`. Only importer of `garminconnect` | `sign_in()`, `sync_plan()`, `run_queue()`, `calendar()` |

**Release placement.** 2.0 holds everything a coached ride needs, including the tag check (it holds back coaching),
breaks, the data profile and workout execution. 2.1 holds what changes FTP or max HR from a ride (suggestions and
test labels, as the brief says) and flags, which need suggestions. The weekly summary (2.1) is a `coach` thread kind.

### 1.2 Allowed dependencies

A module imports only the `api.py` of modules in lower layers. Modules on one line, joined by `|`, may not import
each other. Brackets mark modules that arrive after 2.0.

```
web
coach | sync
(dispatch)                                                     2.3
(calendar)                                                        2.2
(flags)                                                       2.1
(suggestions)                                                 2.1
dataprofile
trends
analysis
activities | health | garmin | athletes | accounts | settings
fit | science
platform
```

`sync` does the orchestration: it asks `garmin` for files and readings, hands them to `activities`, `health` and
`athletes` (weigh-ins), then calls `analysis`, `trends` and `dataprofile`. So `garmin`, `activities`, `health` and
`athletes` never need each other. `athlete_id` is the account id; `athletes` and `accounts` share the number, not each
other's code. Where a page needs two modules on one line, `web` asks each.

### 1.3 CI checks

CI runs ruff, pytest and `lint-imports`, then builds the image. Module boundaries are enforced by import-linter and
one table test, as the brief says. The other pytest tests are each module's own tests (section 1.5). v1 also ran
pip-audit and a container smoke test; they are left out to keep checks in proportion (JP can ask for them back).

**import-linter 2.17, `.importlinter`.** This exact file was run on an empty skeleton of the 2.0 modules: all
contracts kept, and five planted breaks (a layer upward, two same-layer modules, a private file, a library in the
wrong module, `trends` importing `dataprofile`) were each caught.

```ini
[importlinter]
root_package = cyclotron
include_external_packages = True

[importlinter:contract:layers]
name = Modules depend only downwards
type = layers
containers = cyclotron
exhaustive = True
layers =
    web
    coach | sync
    (dispatch)
    (calendar)
    (flags)
    (suggestions)
    dataprofile
    trends
    analysis
    activities | health | garmin | athletes | accounts | settings
    fit | science
    platform

[importlinter:contract:interfaces]
name = Other modules use only a module's api.py
type = private_modules
packages_with_private_modules = cyclotron

[importlinter:contract:garmin-lib]
name = Only garmin talks to Garmin's Personal API
type = protected
protected_modules = garmin_personal_api
allowed_importers = cyclotron.garmin

[importlinter:contract:fit-lib]
name = Only fit reads FIT files
type = protected
protected_modules = garmin_fit_sdk
allowed_importers = cyclotron.fit

[importlinter:contract:anthropic-lib]
name = Only coach calls Anthropic
type = protected
protected_modules = anthropic
allowed_importers = cyclotron.coach

[importlinter:contract:web-lib]
name = Only web serves pages
type = protected
protected_modules = fastapi
allowed_importers = cyclotron.web
```

`exhaustive = True` fails CI if a new module is not placed in a layer. In 2.3 `dispatch` writes workout FIT files
through `fit.api.write_workout()`, so `garmin_fit_sdk` stays inside `fit`. The `dispatch` contract (`garminconnect` only
in `cyclotron.dispatch`) is added with 2.3: import-linter refuses a protected contract for a library nothing imports
yet (checked).

**The one table test, `tests/test_tables.py`.** It builds an empty database with every module's migrations and
checks:

1. Every table a module creates is named `<module>_<name>`.
2. No module's Python files name another module's table.
3. Every table holding athlete data has `athlete_id INTEGER NOT NULL`. The shared tables (`platform_migrations`,
   `platform_events`, `settings_values`, `accounts_users`, and from 2.1 `flags_rules`) are listed in the test by name.
4. Every table is `STRICT` (v1 `tests/test_schema_rules.py`).

There are no foreign keys between modules: a cross-module reference is a plain id. Inside a module, foreign keys are
on and indexed (v1's rule).

### 1.4 File size limits

**Choice:** at most 300 lines in a Python file, 150 in an `api.py`; one migration file per change. v1's largest
coach file was 918 lines (`coach_package.py`). A file that grows past the limit is split inside its module. Checked
when code is written, not by CI, because the brief limits CI to the two boundary checks; a line-count check is one
line if JP wants it.

### 1.5 Tests that prove the rules

- **Ported v1 tests.** v1's own tests for each carried function become pass/fail checks in the module that now owns
  it (annex Part A). v1's assertions stay; only names change. The map from v1 test file to v2 module is in
  `traceability.md`. v1 tests that test v1's schema, migrations or pages (`test_migration_*`, `test_fit_tables` table
  parts, `test_style`, `test_accessibility`, `test_code_docs`) are not ported, because those parts are rebuilt; the
  figures their page tests check are ported to the module that computes them.
- **Part E edge cases.** One named test each, in the file `traceability.md` gives.
- **Every Part D constant.** `tests/test_annex_constants.py` reads Part D of the annex and checks that each carried
  constant exists in its v2 module with v1's value, unless Part B or a "not carried" row says otherwise.
- **Real rides.** A small set of JP's and Sofia's FIT files, with v1's figures for them read from v1's database, run
  through `analysis` as a regression check (brief: "the app's figures for 5 rides match a hand check"). Kept out of
  the repository (private data); run on JP's machine or the server before a release.

---

## 2. Data model

One SQLite file, `/data/cyclotron.db`, in WAL mode with STRICT tables (v1's setup). Each module's migrations live in
its own `migrations/` folder, numbered from 0001; `platform` runs them bottom layer first and records
`(module, number)` in `platform_migrations`. A backup is taken before any migration runs (v1). Times are UTC ISO
strings; a day is the athlete's local date.

v1's dated-values pattern is kept: a value has `valid_from_date`, `entered_utc`, `replaced_utc`, `method` and
`source`, and nothing is overwritten. Settings that change how a ride is worked out (ERG setting, spin-up, set HR)
are dated too and frozen into each bundle the first time it is processed (annex C.1.9, C.8.3, C.9.5).

| Module | Tables |
| --- | --- |
| `platform` | `platform_migrations` (module, number, applied_utc) · `platform_events` (athlete_id nullable, module, level, text, utc) |
| `accounts` | `accounts_users` (id, username, password_hash, is_admin, must_change_password, disabled, failed_logins, locked_until_utc, created_utc) |
| `settings` | `settings_values` (key, value or value_encrypted, updated_utc) |
| `athletes` | `athletes_profiles` (athlete_id, name, time_zone, sex, birth_date, power_meter, chest_strap, intensity_mix, onboarded_utc) · `athletes_values` (athlete_id, kind ftp/max_hr/weight/cp/w_prime/p5_baseline, value, valid_from_date, measured_utc, method, source, activity_id, suggestion_id, detail_json for a weigh-in's BMI and body composition, entered_utc, replaced_utc) · `athletes_ride_settings` (athlete_id, kind erg/spin_up_s/set_hr, value, valid_from_date, entered_utc) · `athletes_coach_profiles` (athlete_id, version, schema_version, sections_json, source, created_utc, confirmed_utc, replaced_utc) · `athletes_coach_settings` (athlete_id, input_level, detail, encouragement, updated_utc) |
| `garmin` | `garmin_links` (athlete_id, key_encrypted, key_expires_date, added_utc, last_ok_utc, last_error) · `garmin_activity_files` (athlete_id, garmin_activity_id, summary_json, start_utc, status pending/done/failed, attempts, last_error, fit_path, fetched_utc) · `garmin_health_raw` (athlete_id, kind, calendar_date, status found/empty/failed, data_json, attempts, fetched_utc) |
| `activities` | `activities_items` (id, athlete_id, garmin_activity_id, fit_reader_version, sport, sub_sport, indoor, name, workout_name, start_utc, local_date, timer_s, elapsed_s, moving_s, distance_m, ascent_m, descent_m, food_kcal, drink_ml, sessions, hidden) · `activities_parts` (activity_id, athlete_id, session_no, session_json, laps_json, events_json, workout_steps_json, climbpro_json, device_json, zones_target_json, time_in_zone_json, sets_json, has_workout, decode_notes_json) · `activities_streams` (activity_id, athlete_id, session_no, columns_json, data compressed) · `activities_input` (activity_id, athlete_id, label (what the athlete set out to do, or the test), notes, rpe, rpe_source, feel, feel_source, check_answered, check_note, updated_utc); migration 0002 (JP 11 Dec) maps v1 labels, drops off_day and activities_keep_label |
| `health` | `health_days` (athlete_id, date, resting_hr, hrv_overnight_ms, sleep_s, sleep_start_utc, sleep_end_utc, overnight_hr, breathing_brpm, steps, sleep_stages_json, spo2_avg, floors_up, hr_high, updated_utc) |
| `analysis` | `analysis_bundles` (activity_id, athlete_id, session_no, local_date, processing_version, values_used_json, settings_used_json, bundle_json, waiting_json, computed_utc) · `analysis_best_efforts` (activity_id, athlete_id, local_date, duration_s, start_s, watts, after_kj_per_kg, kj_per_kg_above_cp, in_effort) · `analysis_steady_blocks` (activity_id, athlete_id, local_date, band, start_s, duration_s, avg_power, avg_hr, watts_per_beat, ef, decoupling_pct, temperature_c) · `analysis_hr_minutes` (activity_id, athlete_id, local_date, minute, hr, watts) · `analysis_tag_checks` (activity_id, athlete_id, result, hr_share, power_share, answer, answered_utc) · `analysis_cp_from_rides` (athlete_id, as_of_date, cp, w_prime, points_json) |
| `trends` | `trends_daily` (athlete_id, date, trimp, session_rpe, load_7d, usual_load, fitness, fatigue, form, settling, resting_hr_7d, hrv_7d, sleep_7d, overnight_hr_7d, breathing_7d, steps_7d, readings_json, markers_json, set_hr, watts_at_set_hr, ef_6, fitness_line, fitness_colour, estimated_ftp, intensity_json) · `trends_breaks` (athlete_id, start_date, end_date, found_by, kind, notes, answered_utc) |
| `dataprofile` | `dataprofile_days` (athlete_id, date, profile_json, computed_utc) |
| `coach` | `coach_actions` (id, athlete_id, message_id, kind, proposal_json, status open/accepted/declined, decided_utc) · `coach_threads` (id, athlete_id, kind activity/general/onboarding/weekly/flag/break, activity_id, flag_id, break_start_date) · `coach_messages` (id, thread_id, athlete_id, role, kind question/answer/note/reply/chat, note_version, stale, sources_json, text, body_json, package_id, call_id, created_utc) · `coach_packages` (id, athlete_id, sections_json, rendered_text, sha256, built_utc) · `coach_calls` (id, athlete_id, kind, model, effort, input_tokens, cache_read_tokens, cache_write_tokens, output_tokens, stop_reason, error, started_utc, duration_ms) |
| `sync` | `sync_state` (athlete_id, health_done_date, last_open_sync_utc, history_done) · `sync_runs` (athlete_id, kind, started_utc, finished_utc, result, text) |
| `suggestions` (2.1) | `suggestions_items` (athlete_id, kind, value, activity_id, evidence_json, status open/accepted/dismissed, created_utc, decided_utc) · `suggestions_tests` (activity_id, athlete_id, label, test_date, result_value, lap_json, confirmed_utc) |
| `flags` (2.1) | `flags_rules` (rule, priority, kind, every_level, weekly_exempt: v1's nine rows) · `flags_items` (athlete_id, rule, direction, measure, found_date, figures_json, status, answer, suggestion_id, created_utc, answered_utc) |
| `calendar` (2.2) | `calendar_workouts` · `calendar_workout_versions` · `calendar_workout_steps` · `calendar_workout_targets` · `calendar_sessions` (with `source` athlete/coach) · `calendar_matches` · `calendar_notes` · `calendar_changes` (what changed, who asked, where from); each with athlete_id, columns in `docs/drafts/m2-planned-sessions.md` section 9. Goals are not here: `athletes` owns them (revised 16 Dec; before, this row listed `calendar_goals` and `calendar_versions`) |
| `dispatch` (2.3) | `dispatch_sessions` (athlete_id, session_encrypted, updated_utc) · `dispatch_jobs` (athlete_id, kind send/move/remove, session_id, session_version, status, attempts, last_error) · `dispatch_workouts` (athlete_id, session_id, connect_workout_id, connect_schedule_id, workout_version_id, sent_utc) · `dispatch_calendar_items` (athlete_id, date, item_json, read_utc) |

**FIT storage.** The original file stays on disk at `/data/fit/athlete_<id>/<garmin_activity_id>.fit` (v1's
layout). Only the parts the figures and coach use are stored (JP, 10 Dec): session, laps, events, workout steps,
ClimbPro and device as JSON, and the 1-second records as one compressed stream per session. v1's ~120 generated FIT
tables are not rebuilt; `tools/fit_schema.py` is not carried for that reason.

**Notes are never overwritten.** A note is a message; a re-think is a new message with the next `note_version`.
A note goes stale when what the athlete set out to do, notes, RPE, feel, the heart-rate answer, processing version or prompt version changes (annex
C.15.2); it is marked stale, not rewritten. Each note stores those values in `sources_json`, and `coach` compares them
with the current ones when the thread is read, so lower modules never have to tell `coach`.

---

## 3. Garmin Personal API fetch

**Library:** `garmin-connect-personal-api-python` 1.1.0, Garmin's own, still the latest on PyPI on 10 Dec 2026.
Read only. The key is exchanged for a bearer token that `PersonalApiAuthenticator` caches in a file and renews when
under an hour is left (library `auth.py`). v1's per-athlete lock around the token file is kept. One 401 retries
with a fresh token (v1). v1's key-expiry warning (7 days, `KEY_EXPIRY_WARNING_DAYS`) is kept.

| Need | Library call | Fields used (v1's parsing, `health.py`) |
| --- | --- | --- |
| New activities | `search_activities(start, limit=100, start_date, end_date)` | id, `typeKey`, `movingDuration`, `caloriesConsumed`, `waterConsumed` |
| Original FIT | `download_activity(id)` | ZIP bytes; the `.fit` is taken out (v1 `extract_fit`) |
| Sleep, overnight HR, breathing | `get_daily_sleep(day)`, `get_daily_sleep_summaries(start, end)` | `sleepTimeSeconds`, stage seconds, `avgHeartRate`, `averageRespirationValue`, `averageSpO2Value` |
| Overnight HRV | `get_daily_hrv(day)`, `get_daily_hrv_summaries(start, end)` | overnight average |
| Resting HR, steps, floors, day's highest HR | `get_daily_summaries(start, end)` | `heartRate.restingValue`, `heartRate.maxValue`, steps, floors |
| Weigh-ins | `get_weight_measurements(start, end)` (30-day ranges, v1) | weight; 0 in body composition means none (annex C.9.2) |
| HR zones and profile (2.1 zone check) | `get_heart_rate_zones()`, `get_user_profile_settings()` | |

Body Battery, stress, Sleep Score, VO2 max, fitness age and Garmin's other estimates are not fetched (JP's
decisions; annex Part B 11). Every response is kept whole in `garmin_health_raw`, so a figure can be re-read later.

**Activities.** Fetched when the athlete opens the app (at most every 15 minutes, v1 `OPEN_SYNC_MIN_GAP_MIN`) or
presses refresh (brief; no polling), one fetch per athlete at a time. **Choice:** each fetch searches the last 7 days,
not only from one day before the newest stored activity as v1 did, so an activity that reached Garmin late is still
found; known ids are skipped. Every download has a status; a failed one is retried on every later fetch and shown
in Settings › Garmin (v1 skipped it forever). Sport from the FIT file, else Garmin's `typeKey` through v1's 14-entry
map (annex C.1.8, E.27).

**Health, morning window.** v1's window is kept (JP): 06:00 to 10:00, every 15 minutes (v1 constants), now in **each
athlete's own time zone** (v1 used the server's). Each kind is fetched on its own, so resting HR, HRV and weigh-ins
no longer wait for sleep (JP). Opening the app after 10:00 runs a check if today is incomplete; before 06:00 it does not (v1 `health_due`).

**Re-asking missed days.** Each morning run re-asks the last 7 days for any kind still missing, one range call per
kind, to catch late watch syncs and failed fetches (JP). **Choice:** 7 days, the window of the 7-day averages in D2
section 9. After that a day with no data stays blank, shown as "no data from Garmin", never estimated.

**Onboarding history.** When the key is saved, `sync` fetches 90 days of activities and health in the background,
health in 30-day range calls (v1 `HISTORY_DAYS`, `HISTORY_CHUNK_DAYS`). Past activities get figures but no notes.
(A longer span would let fitness settle sooner: its 42-day start value still weighs e^(−90/42) = 12% after 90 days.
Home says when it is still settling, D2 open point 2, so v1's 90 stays.)

**Unknown, checked at the first real fetch:** whether Garmin limits how far back history goes, and any rate limit
(the library documents none). Field names are v1's, which ran against live responses; test fixtures are taken from
v1's stored raw responses in JP's data copy, with personal values replaced.

---

## 4. Logins and separate data

- Sign-up (changed in testing, 11 Dec): `/signup` is open until two accounts exist, then closes by itself; the
  first account is the admin. The admin can still create accounts with a one-time password.
- Passwords: scrypt from the Python standard library with v1's parameters (n 2^14, r 8, p 1; `security.py`).
  Session: a signed cookie (itsdangerous, v1) with its key in `/data`. Every form POST carries a CSRF token (v1).
- The admin flag covers shared settings only (Anthropic key, model, accounts). The admin sees no other athlete's
  activities, health or coach threads.
- **Separation by design:** the athlete id comes only from the session, never from a URL or form. Every interface
  function that touches athlete data takes `athlete_id` first, and every query filters on it. The table test checks
  every athlete table has the column. Garmin tokens and FIT files sit in per-athlete folders. A coach package is built
  from one athlete's data only.
- Secrets (Garmin keys, the Anthropic key, 2.3's Connect session) are encrypted with Fernet using a key file created
  on first start in `/data` (v1 `security.py`). No secret is in the code, image or repository.

---

## 5. Onboarding and settings

- **Form** (annex Part B 13): name, time zone, sex, birth date, FTP and max HR with how each is known, power
  meter, chest strap, Garmin key, and a required weight in kg (30-200; JP 16 Dec, replacing "no weight" of 10 Dec); Garmin weigh-ins replace it from their date. Entry limits are v1's (annex E.28: FTP 30-600 W, max HR 120-230, set HR 60-200,
  comma accepted). One birth-date range is used (annex E.23 left it open): 1900 to before today.
- **Profile form** (changed in testing, JP 11 Dec, commit 09facbc): the coach profile's sections are filled in a
  plain form at first login, not in a coach chat; no tokens are spent. It stays editable in Settings > Coach
  profile. Zones as % and the copy-to-Garmin prompt live in Settings > Your numbers.
- **Coach settings** per athlete: input level, detail, encouragement; defaults suggestions (JP, 10 Dec: the coach suggests, the athlete accepts each), standard, measured.

---

## 6. Per-activity processing and the stored bundle

`sync` runs this for each new activity, then `trends.refresh_from()` and `dataprofile.refresh()`:

1. `garmin` downloads the ZIP and saves the `.fit`.
2. `activities.add_from_fit()` calls `fit.read()` (annex C.1, E.2): non-activity files ignored, `hr` messages
   merged, synthetic session for a cut file, Edge/Epix end-time fix, decode errors kept as notes. Parts and streams
   are stored per session. One bad file never stops the rest (v1).
3. `analysis.process()`, per session, with the values from `athletes.values_on()` and the settings from
   `athletes.settings_on()` for the activity's day, frozen into the bundle the first time:
   1. **Timeline** (D2 17, annex C.1): timer events, carry-forward and its resets, the 50% rule, stops; indoor, chest
      strap, smart trainer and ERG.
   2. **Ride figures** (D2 2, annex C.2): NP from 30 s with pauses (Part B 1), IF, TSS, VI, kJ, max HR over 5 s, HR
      minutes, moving time, energy split, share above FTP, L/R balance, standing.
   3. **Zones** (D2 3, annex C.3): power Z1-Z7 with coasting, HR Below Z1 to Above max, half-up edges; intensity bands.
   4. **Load** (D2 4, annex C.4): TRIMP on the 7-day resting HR with 3 readings (Part B 2), or waiting; session RPE.
   5. **Best efforts** at the 21 durations (Part B 3), each with kJ/kg done before it and kJ/kg above CP.
   6. **CP and W′ in force:** the tested CP from `athletes`, else CP from rides (D2 7); W′ balance, its low point, W′
      used per effort and per ride (kJ and % of W′). **Choice:** W′ refills by Skiba 2012's exponential form, D2's
      method, not v1's differential form; v1's energy-split tests are ported, its refill values are not, and both
      forms are compared on real rides when `analysis` is built (section 11).
   7. **Efforts** (D2 5, annex C.5-C.6): v1's hard efforts, tempo and sweet spot blocks and sprints (which still set
      the label), CP-model sustained and maximal efforts, matches, steady blocks with watts per beat, laps and steps;
      repeats into sets; base and suggested label; the breakdown line.
   8. **Climbs, terrain and timeline** (D2 5, annex C.7): climbs from ClimbPro when the file has it, else the app's own
      by D2's rule (at least 500 m, average 3% or more, score over 1,500, Cat 4 to HC) on 3 m-smoothed altitude;
      the timeline sections by v1's rules (20 m climbs, 10 m rises) with ClimbPro first; gradient, metres climbed and
      climb membership on each effort; power and HR by third (or by hour from 3 hours).
   9. **Aerobic efficiency and durability** (D2 6, 8): whole-ride EF and drift (v1) plus EF and decoupling per Power
      Z2 block of 20 minutes or more; durability rows; v1's last-hour durability.
   10. **Workout execution** (D2 14, annex C.8) when a workout was followed, or ERG completion.
   11. **Heart-rate check** (D2 16, annex C.11.7; JP 11 Dec) for rides the data shows were easy or steady, with an FTP.
   12. **Signals** (D2 10): IF above 1.05 for about 60 minutes; highest 5-second HR above max (chest strap); maximal
       efforts or CP from rides well above what the current FTP predicts (a reason for a test, never a new FTP). The
       fourth signal, a test after a long break or illness, comes from `trends` breaks in `suggestions` (2.1).
4. The bundle is stored with the values and settings used and `processing_version`. A figure that cannot be worked
   out yet is stored as waiting, never as zero, and filled in when its readings arrive.

Other sports get the parts D2 section 12 lists for them: duration, moving time, pace and running dynamics for runs,
work time, sets and reps for strength, HR zones, TRIMP, session RPE and a timeline for runs, hikes and walks.
Multisport files are processed per session and get no note (annex C.1.10).

**Reprocessing:** a value or setting with a start date in the past reprocesses that athlete's activities from that
date; raising `processing_version` reprocesses everything; late health fills waiting figures. Otherwise old
activities never move (v1 rule). Comparisons read stored bundles; nothing is recomputed to compare (JP, 10 Dec).

**Choice:** `numpy` for the 1-second maths. A 5-hour ride is 18,000 samples and the maximal-effort search runs over
many durations; pure Python loops would make reprocessing slow. It is the one new dependency. Results must match
v1's ported tests, including half-up rounding (annex C.2.8).

**Bundle contents** (D2 section 12, parts 2-4, and annex C.2.7, C.14.7, C.14.9): sport, indoor or outdoor and
trainer mode, duration, elapsed time, moving time where it applies, work time, distance, ascent and descent outdoors,
average speed, cadence, average and max power, average and max HR, average and max temperature, L/R balance and
standing %, food and drink, off day; ride figures; energy split and ride-level W′ used (kJ and % of W′); per-lap and
per-step figures; walking and hiking pace, cadence and steps; running power and grade-adjusted pace; power zones with
coasting and HR zones; TRIMP or why it is missing; RPE, feel and notes with where each came from, or that they are
missing; efforts with start time and distance, duration, power, NP, % of FTP and CP, HR, cadence, gradient, W′ used
and kJ before; sets and the breakdown line; climbs and the timeline sections; best efforts; W′ balance low point;
EF, decoupling and durability; execution; tag check; signals; label and the keys for finding comparable rides; the
allowed tables (efforts, laps, workout steps) and what a short note leaves out. Every figure has a stable key (for example `efforts.3.np`) that the coach must cite (v1).

**Checked on real rides when `analysis` is built** (D2 open points 5 and 6): the durability kJ/kg steps and the own
climb finder against ClimbPro on rides that have both. JP's data folder (approved for this thread) holds the FIT files.

---

## 7. Coach flow

### 7.1 What happens

1. **Get coaching** on an activity. "What did you set out to do?" is optional (JP 11 Dec), with the button matching
   the kind from the data outlined. If its heart-rate check is open, that is answered first (annex C.11.7). RPE and feel
   boxes appear if the FIT file lacked them (skippable), with an optional note.
2. **Check call:** the coach returns questions (each with what its answer changes, at most 8) or goes straight to the
   note. The format is fixed with structured outputs.
3. **Answers**, then the **note call.**
4. **Reply checks** in Python before anything is saved (annex C.15.1, E.21): sections within the detail setting,
   allowed groups and tables, every figure and table key present in the package, text limits. A failing reply saves
   nothing and the call is retried once (**Choice**; v1 refused it and stopped).
5. **Conversation:** later replies use the same layout (Part B 7). A re-think saves a new note version; a stale note
   is marked, and Get coaching writes a new one keeping the old.
6. **Coach page** uses the same machinery with its own package (no activity part).
7. **Home** asks `coach.needs_you()`: notes ready, replies, questions waiting, open heart-rate checks and break questions.

### 7.2 What is sent, in order, and what is cached

Prompt caching matches the start of the request byte for byte, so the parts that change least go first
([Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)).

| Order | Part | Changes when | Cache breakpoint |
| --- | --- | --- | --- |
| 1 | House rules and the Coaching methods text (D2) | A new app version | Yes |
| 2 | The athlete: coach settings, coach profile, values in force with dates and methods (D2 12 part 1) | A value, setting or the profile changes | Yes |
| 3 | The package: D2 12 parts 2-11 (this activity, efforts, aerobic and durability, load for 6 weeks, the last 14 mornings with overnight HR, breathing rate and steps against usual, the Day section of annex C.14.6 (4- and 6-week bands, set HR, watts at set HR, EF, fitness line, recovery signal, conditions table), comparables, same workout, history, the whole data profile as of the activity's day (annex Part B 19) with power records trimmed to 8 durations (5 s, 1, 5, 20, 60 min, 2, 4, 6 h; D2 12 part 8), execution, signals and flags, memory and recent threads, and from Milestone 3 the current plan and this week's sessions; the plan is not in the package in Milestone 2, which adds no AI call (JP, 16 Dec)) | New data | Yes |
| 4 | The thread so far and the new message | Every call | Automatic caching on the tail |

Full notes go to rides, runs, hikes and walks of 6 km or 90 minutes; others get a short note, which leaves out the
timeline, sections, tables and conditions table, and the detail setting caps the sections (annex C.14.7, C.14.8, E.20).
The package is built fresh for every call and stored with the message it produced (brief). It is rendered
deterministically (fixed order, no "now" in the cached parts), so an unchanged package is byte-identical. Cache
entries last 5 minutes, which covers check, answers and note on one activity; a reply days later pays full price
once. Cache reads cost about a tenth of fresh input on most models and a twentieth on Opus 5.5 and Sonnet 5.5;
writes cost 1.25 times. The shortest prefix that caches on current models is 512 tokens; part 1 alone is above it.

**Never sent:** Garmin's estimates, GPS tracks, 1-second records, the other athlete's data, keys, passwords, email
addresses (brief).

**What the coach saw:** each coach message links to its stored package in readable sections, with a raw-text toggle
and that call's token counts.

### 7.3 Model and call settings

| Setting | Value | Source |
| --- | --- | --- |
| Model | `claude-opus-5-5` by default (JP, 10 Dec); admin can switch. v1 used `claude-sonnet-5-5` | v1 `coach_api.MODEL` |
| Thinking | Adaptive | Opus 5.5 and Sonnet 5.5 reject turning it off |
| Effort | Check `medium`, note `high`, flag `medium`, onboarding `medium`, key test `low` (v1); reply `high`, chat `medium`, weekly `high`, plan `high` (**Choice**: a reply can rewrite a note, so it matches the note; chat matches flag; the weekly summary and plan weigh a whole block like a note) | v1 `coach_api.EFFORTS`; set explicitly because Opus 5.5 defaults to `medium` |
| Output | Structured outputs (`output_config.format`) with Pydantic models | v1 used structured JSON replies |
| Client | The `anthropic` Python SDK, streaming, 2 retries | v1 called the API with httpx and retried twice (`MAX_RETRIES`); the SDK does the same |
| Refusals | Server-side fallback, `fallbacks: "default"` | Anthropic API docs |
| Errors | v1's table: credit run out, key refused, spend limit reached, rate limit, overload | v1 `coach_api.classify()` |

**No spending cap in the app** (JP). When Anthropic refuses for credit or a spend limit, the coach pauses with a
plain message and everything else keeps working (v1, brief).

---

## 8. Background work

One process (uvicorn, one worker, as v1) runs a background thread started by `sync`:

| Job | When |
| --- | --- |
| Morning health per athlete | Every 15 min, 06:00 to 10:00 athlete-local, until complete; re-asks the last 7 days |
| Activities and pending FIT downloads | On app open (at most every 15 min) or refresh |
| Onboarding history | Once, when the key is saved |
| `trends` and `dataprofile` refresh | After any new activity or health day |
| Backup of the database and the FIT files | Nightly at 03:00, one archive (`cyclotron.db` and `fit/`, no keys or tokens), keep the newest 30; made on start if the night was missed (v1 `backup.py`) |

One process keeps v1's in-memory per-athlete locks valid; it is enough for two people.

---

## 9. ZimaOS deployment

Kept from v1, which runs on JP's ZimaOS server today:

- Image `ghcr.io/jryds/cyclotron-coach`, built and pushed by GitHub Actions after the checks pass; Python 3.12 slim;
  runs as an unprivileged user after fixing `/data` ownership (v1 `Dockerfile`, `entrypoint.sh`).
- `docker-compose.yml` with the `x-casaos` block ZimaOS reads, volume `/DATA/AppData/cyclotron-coach:/data`, health
  check on `/healthz`, `restart: unless-stopped`.
- **Choice:** port 8743, so v1 on 8742 keeps running until 2.0 is in use.
- `/data` holds the database, `fit/`, `tokens/`, `backups/`, the encryption key and the session key.
- Updating: JP presses update in ZimaOS after the GitHub build finishes (v1 routine).

---

## 10. 2.1 to 2.3

- **2.1** `suggestions` reads `analysis` signals and `trends` (estimated FTP, watts at set HR) and offers FTP, max
  HR and test suggestions by v1's rules (annex C.10, E.16); test labels set FTP or the 5-minute baseline after the
  athlete confirms (annex C.9.3). An accepted value is written through `athletes.add_value()`, then
  `analysis.reprocess_from()`. `flags` runs v1's nine rules and limits (annex C.13); Home shows them as app text and `coach` words one only on
  "Ask the coach" (D4). The
  weekly summary is a `coach` thread kind. The zone check reads Garmin's HR zones through `garmin`.
- **2.2** `calendar` holds sessions and workouts (targets as %, annex C.17.1-2), versions, matching
  rides to sessions and copying the intent only while the ride has no coach note (annex C.5.10, E.25; JP, 16 Dec), Unmatch, notes and a record of each accepted plan change. Goals stay in `athletes`. Each session change raises its version; `dispatch`
  (2.3) reads those versions to queue send, move and remove, so `calendar` needs nothing above it. `coach` proposes changes through `calendar`; nothing
  changes without the athlete's yes.
- **2.3** `dispatch` holds the python-garminconnect session and v1's job queue (annex C.17.3-4, E.26). If the library
  breaks, 2.2 still works and workouts are copied by hand (brief).

Each adds one module in its own layer; no 2.0 interface changes (2.3 adds one function to `fit.api`).

---

## 10a. Screens (D4) in the design

`docs/d4/screens.md` (agreed with JP, 10 Dec) sets what `web` shows; every figure comes from a module's interface.

| Screen part | Comes from |
| --- | --- |
| Home, For you: ready for coaching, note ready, replies, open heart-rate checks and break questions | `coach.needs_you()`, `analysis` (heart-rate checks), `trends.breaks()` |
| Home, For you: flags and suggestions (app text, no tokens; "Ask the coach" opens Coach chat with the flag package) | `flags.due()`, `suggestions.open()` (2.1) |
| Progress, Recent wins: new records (21 power durations, best block EF, best durability); moved from Home "For you" (JP 16 Dec); not sent to the coach | `dataprofile` (records part, extended with EF and durability records; wins in a private `_wins.py`) |
| Home, This morning; Your figures; Intensity mix (2.0) | `trends.day()`, `athletes.values_on()` |
| Figure history (steps where a test or accepted suggestion set the value) | `trends.series()`, `athletes` dated values |
| Activities list, activity page, Open in Garmin Connect | `activities`, `analysis.bundle()`, `coach.thread()` |
| Action cards (Accept / Decline under a coach message) | `coach_actions`; an accepted card calls the owning module: `athletes` (coach profile, intensity mix, and from 2.1 FTP, max HR, CP), `trends` (days as break or illness), `calendar` (2.2) |
| Settings, What the coach knows | `athletes.coach_profile()`, `dataprofile.as_of(today)` |
| Settings, zones as % with watts and bpm | `science` zones on `athletes.values_on(today)` |

**Building `web`** (agreed with JP, 10 Dec): no separate visual mock-up step. Pages are built on v1's `style.css`
(palette and Open Sans), and Home and the activity page are shown to JP on the real app before the other screens are
built.

**Weekly summary package (2.1):** the finished Monday-Sunday week's stored bundles (never reprocessed), that week's
`trends` rows (load, fitness/fatigue/form, mornings, intensity mix), the data profile as of the week's last day, open
flags and suggestions, and the week's coach notes as date, headline and section titles.

---

## 11. Unknowns and when they are checked

| Unknown | Checked |
| --- | --- |
| Garmin history depth and rate limits | First real fetch |
| The Garmin Connect activity link opens the app or the website | On the phone, in 2.0 |
| Durability steps and own climbs against ClimbPro | On JP's and Sofia's rides, when `analysis` is built |
| W′ balance: Skiba 2012 against v1's differential refill | On JP's and Sofia's rides, when `analysis` is built |
| Real token use and cost per call | From `coach_calls` after the first coached rides |

## 12. Decided by JP (10 Dec)

1. **Coach model: Opus 5.5 by default (JP, 10 Dec).** v1 used Sonnet 5.5. Opus 5.5 is the default, switchable in admin settings, because
   coaching judgement is the product and the cost gap is small for two people. Prices (Anthropic, Dec 2026): Opus
   5.5 $4 in and $20 out per million tokens, Sonnet 5.5 $2 and $10. **Estimate, not measured:** about 12,000 tokens
   in and 3,000 out per call, three calls a ride, 32 rides a month for two athletes is roughly $10 a month on Opus
   and $5 on Sonnet before caching. 2.0 logs real use. Plan call (M3): tests record fake-client placeholder numbers
   in `coach_calls` (`input_tokens=10`, `cache_write_tokens=100`, `cache_read_tokens=0`, `output_tokens=5` —
   placeholders, not a real estimate); real figures come from `coach_calls` on JP's server.
2. **Screen-only v1 figures** (annex C.18): **decided by JP, 10 Dec: left out.** The coach doesn't need them and
   Garmin Connect shows them. Their rows in `traceability.md` say "not built".

## Sources

v1 code at commit 1237691: `app/garmin.py`, `app/sync.py`, `app/health.py`, `app/config.py`, `app/security.py`,
`app/backup.py`, `app/coach_api.py`, `app/coach_timeline.py`, `app/activity_store.py`, `Dockerfile`,
`docker-compose.yml`, `entrypoint.sh`, `requirements.txt`, `tests/`. Libraries: `garmin-connect-personal-api-python`
1.1.0 (`client.py`, `auth.py`, README); `import-linter` 2.17 (`contracts/layers.py`, `private_modules.py`,
`protected.py`). Anthropic: [models and pricing](https://platform.claude.com/docs/en/about-claude/models/overview),
[prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Inputs: the v2 product
brief, D2 and its annex, the v1 write-up.
