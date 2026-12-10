# CycloTron Coach technical design (D3)

10 Dec 2026 · draft for JP and an Antigravity check

Release 2.0 is designed in full here. Releases 2.1 to 2.3 are sketched only as far as they decide the module list.
Every fact is checked against v1's code (JRyds/cyclotron at 1237691), the library source, or the inputs: the
[v2 product brief](https://claude.ai/artifact/XHZw2KtvC6jcnUpFvEr9bT), the D2 methodology (`docs/d2/`) and the
[v1 write-up](https://claude.ai/artifact/PJwQZkECivQmyfeJQGJ5B6). Numbers with no source are marked **Choice** with
the reason; facts not yet checkable are marked **Unknown** with when they get checked.

**Fixed (JP's must-haves):** Critical Power and W′ (test and from rides), aerobic efficiency, durability, and effort
detection on any terrain beyond ClimbPro (low-grade hill repeats, flat efforts). Nothing in this design cuts or
narrows a feature of the brief or D2. The v1 features this design does not carry are listed in section 11 for JP to
decide.

**Waiting on D2:** the D2 thread is auditing v1's ride processing (ride_parts, coach_package and the rest) against
D2. Sections 6 and 7 (ride processing and the coach bundle) follow D2 as it stands today and will be updated when
that audit lands. Everything else does not depend on it.

---

## 1. Modular design

The app is one Python package, `cyclotron`, made of 13 modules in 2.0. Each module is a folder that holds its own
code, its own tables (its own migrations) and its own tests. Other modules may import only its `api.py`. Every other
file in the folder starts with an underscore, which makes it private, and import-linter enforces that.

```
cyclotron/
  activities/
    api.py              the only file other modules may import
    _store.py           private code (any number of small files)
    migrations/0001_activities.sql
    tests/
  ...
```

### 1.1 Module list (2.0)

| Module | Owns | Interface (`api.py`) gives |
| --- | --- | --- |
| `platform` | The data folder, the SQLite connection, the migration runner, encryption (Fernet), the clock, the event log | `connect()`, `migrate_all()`, `encrypt()`/`decrypt()`, `data_path()`, `log()` |
| `science` | Every D2 formula as pure functions. No database, no files, no web | NP, IF, TSS, VI, zones, TRIMP, fitness/fatigue/form, the six effort detectors, repeats, ride label, climbs, EF and decoupling, CP fit and W′ balance, durability, FTP and max HR signals, 7-day baselines |
| `fit` | Decoding a FIT file into plain data. Only importer of Garmin's FIT SDK. No tables | `read(path) -> ParsedActivity` (session, laps, 1-second records on timer time, events, workout steps, ClimbPro events, device) |
| `accounts` | Logins, password hashes, admin flag | `create()`, `verify()`, `change_password()`, `reset()`, `disable()`, `is_admin()` |
| `settings` | Shared admin settings: the Anthropic key (encrypted), the coach model and efforts | `get()`, `set()`, `anthropic_key()` |
| `athletes` | Profile (name, time zone, sex, power meter, chest strap), dated values (FTP, max HR, weight, CP, W′), the coach profile and its versions | `profile()`, `values_on(athlete, day)`, `add_value()`, `coach_profile()`, `save_coach_profile()` |
| `garmin` | The Personal API key (encrypted), token cache, every download and its status, raw responses. Only importer of `garmin_personal_api` | `check_key()`, `new_activities()`, `download_pending()`, `fetch_health(days)`, `status()` |
| `activities` | Activity records, the stored FIT parts and 1-second streams, hide/unhide, RPE, feel and label set by the athlete | `add_from_fit()`, `list()`, `get()`, `streams()`, `hide()`, `set_rpe_feel()`, `set_label()` |
| `health` | Typed morning readings per day: resting HR, overnight HRV, sleep duration, weigh-ins | `save_day()`, `days(athlete, from, to)`, `missing_days()` |
| `analysis` | Per-activity processing and the stored bundle; best efforts and steady blocks kept for 90-day look-ups | `process(activity)`, `bundle(activity)`, `reprocess_from(athlete, day)`, `best_efforts()`, `aerobic_blocks()` |
| `trends` | Day-by-day series: load, fitness, fatigue, form, morning baselines, CP from rides, EF and durability trends | `refresh_from(athlete, day)`, `series()`, `today()` |
| `coach` | Coach threads, messages, note versions, the package each call was sent, calls and token use. Only importer of `anthropic` | `start(activity)`, `answer()`, `reply()`, `chat()`, `onboarding()`, `thread()`, `needs_you()` |
| `sync` | When things run: fetch on open or refresh, the morning health window, onboarding history, re-asking missed days, nightly backup | `on_open(athlete)`, `refresh(athlete)`, `start_background()`, `status()` |
| `web` | Pages and forms. Displays only; no figures or coaching logic. Only importer of FastAPI | the FastAPI app |

Later releases add one module each, without changing the 2.0 modules' interfaces:

| Release | Module | Owns |
| --- | --- | --- |
| 2.1 | `suggestions` | FTP, max HR, CP and test suggestions from the signals in `analysis` and `trends`; accept or decline; an accepted value goes to `athletes` |
| 2.2 | `plan` | Goals, phases, weeks, planned sessions and workouts, ride-to-session matching, plan versions |
| 2.3 | `connect` | python-garminconnect sign-in, the job queue that sends, moves and removes workouts, reading the Connect calendar. Only importer of `garminconnect` |

The 2.1 weekly summary is a new thread kind inside `coach`, not a new module.

### 1.2 Allowed dependencies

A module may import the `api.py` of modules in lower layers only. Modules on the same line, separated by `|`, may
not import each other.

```
web
coach | sync
(connect)                                                     2.3
(plan)                                                        2.2
(suggestions)                                                 2.1
trends
analysis
activities | health | garmin | athletes | accounts | settings
fit | science
platform
```

This works because `sync` does the orchestration: it asks `garmin` for files and readings, hands them to
`activities` and `health`, then calls `analysis` and `trends`. So `garmin`, `activities` and `health` never need
each other. `athlete_id` is the account id; `athletes` and `accounts` share the number, not each other's code.

### 1.3 The CI checks

CI runs ruff, pytest and `lint-imports`, then builds the image. Module boundaries are enforced by import-linter and
one table test, as the brief says. v1 also ran pip-audit and a container smoke test; v2 leaves them out to keep the
checks in proportion (JP can ask for them back).

**import-linter (version 2.17), `.importlinter`.** This exact file was run on an empty skeleton of the modules
above: all contracts kept, and four planted breaks (a layer upward, two same-layer modules, a private file, a
library in the wrong module) were each caught.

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
    (connect)
    (plan)
    (suggestions)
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

`exhaustive = True` fails CI if a new module is not placed in a layer. Modules in brackets are optional until they
exist. The `connect` contract (`garminconnect` only in `cyclotron.connect`) is added with 2.3: import-linter refuses
a protected contract for a library nothing imports yet (checked).

**The one table test, `tests/test_tables.py`.** It builds an empty database with every module's migrations and
checks four things:

1. Every table a module creates is named `<module>_<name>`, so ownership is visible in the name.
2. No module's Python files name another module's table. The test reads each module's source for any table name
   that belongs to a different module.
3. Every table holding athlete data has an `athlete_id INTEGER NOT NULL` column. The few shared tables
   (`platform_migrations`, `platform_events`, `settings_values`, `accounts_users`) are listed in the test by name.
4. Every table is `STRICT` (v1's rule, `tests/test_schema_rules.py`).

There are no foreign keys between modules: a cross-module reference is a plain id. Inside a module, foreign keys
are on and indexed (v1's rule).

### 1.4 File size limits

**Choice:** at most 300 lines in any Python file and 150 in an `api.py`; a migration file holds one change. v1's
largest coach file was 918 lines (`coach_package.py`) and mixed packaging with display; 300 lines keeps each file
readable in one sitting. A file that grows past it is split inside its module. This is checked when code is
written, not by CI, because the brief limits CI to the two boundary checks; a line-count check is one line if JP
wants it.

---

## 2. Data model

One SQLite file, `/data/cyclotron.db`, in WAL mode with STRICT tables (v1's setup). Each module's migrations live in
its own `migrations/` folder, numbered from 0001; `platform` runs them bottom layer first and records
`(module, number)` in `platform_migrations`. A backup is taken before any migration runs (v1). Times are UTC ISO
strings; a day is the athlete's local calendar date.

The dated-values pattern from v1 is kept: a value has `valid_from_date`, `entered_utc`, `replaced_utc`, `method` and
`source`; nothing is overwritten.

| Module | Tables (2.0) |
| --- | --- |
| `platform` | `platform_migrations` (module, number, applied_utc) · `platform_events` (athlete_id nullable, module, level, text, utc) |
| `accounts` | `accounts_users` (id, username, password_hash, is_admin, must_change_password, disabled, created_utc) |
| `settings` | `settings_values` (key, value or value_encrypted, updated_utc): Anthropic key, coach model, efforts per call kind |
| `athletes` | `athletes_profiles` (athlete_id, name, time_zone, sex, power_meter, chest_strap, onboarded_utc) · `athletes_values` (athlete_id, kind ftp/max_hr/weight/cp/w_prime, value, valid_from_date, method, source, entered_utc, replaced_utc) · `athletes_coach_profiles` (athlete_id, version, text, confirmed_utc) |
| `garmin` | `garmin_links` (athlete_id, key_encrypted, added_utc, last_ok_utc, last_error) · `garmin_activity_files` (athlete_id, garmin_activity_id, summary_json, start_utc, status pending/done/failed, attempts, last_error, fit_path, fetched_utc) · `garmin_health_raw` (athlete_id, kind, calendar_date, status found/empty/failed, data_json, attempts, fetched_utc) |
| `activities` | `activities_items` (id, athlete_id, garmin_activity_id, sport, sub_sport, name, start_utc, local_date, timer_s, elapsed_s, distance_m, ascent_m, hidden) · `activities_parts` (activity_id, athlete_id, session_json, laps_json, events_json, workout_steps_json, climbpro_json, device_json) · `activities_streams` (activity_id, athlete_id, columns_json, data compressed) · `activities_input` (activity_id, athlete_id, rpe, feel, rpe_source fit/athlete/skipped, label) |
| `health` | `health_days` (athlete_id, date, resting_hr, hrv_overnight_ms, sleep_s, weight_kg, updated_utc) |
| `analysis` | `analysis_bundles` (activity_id, athlete_id, local_date, processing_version, values_used_json, bundle_json, waiting_json, computed_utc) · `analysis_best_efforts` (activity_id, athlete_id, local_date, duration_s, watts, after_kj_per_kg, kj_per_kg_above_cp) · `analysis_aerobic_blocks` (activity_id, athlete_id, local_date, start_s, duration_s, np, avg_hr, ef, decoupling_pct, temperature_c) |
| `trends` | `trends_daily` (athlete_id, date, trimp, session_rpe, fitness, fatigue, form, settling, resting_hr_7d, hrv_7d, sleep_7d, readings_7d) · `trends_cp_from_rides` (athlete_id, as_of_date, cp, w_prime, points_json) |
| `coach` | `coach_threads` (id, athlete_id, kind activity/general/onboarding, activity_id) · `coach_messages` (id, thread_id, athlete_id, role, kind question/answer/note/reply/chat, note_version, text, body_json, package_id, call_id, created_utc) · `coach_packages` (id, athlete_id, sections_json, rendered_text, sha256, built_utc) · `coach_calls` (id, athlete_id, kind, model, effort, input_tokens, cache_read_tokens, cache_write_tokens, output_tokens, stop_reason, error, started_utc, duration_ms) |
| `sync` | `sync_state` (athlete_id, health_done_date, last_activity_check_utc, history_done) · `sync_runs` (athlete_id, kind, started_utc, finished_utc, result, text) |

**FIT storage.** The original file stays on disk at `/data/fit/athlete_<id>/<garmin_activity_id>.fit` (v1's layout).
Only the parts the figures and the coach use are stored (JP's decision of 10 Dec): session, laps, events, workout
steps, ClimbPro and device as JSON, and the 1-second records as one compressed stream per activity. v1's ~120
generated FIT tables are not rebuilt.

**Notes are never overwritten.** A coach note is a message; a re-think is a new message with the next
`note_version`. v1 deleted the old note (`coach_notes.save()`).

---

## 3. Garmin Personal API fetch

**The library.** `garmin-connect-personal-api-python` 1.1.0, Garmin's own (Apache 2.0); still the latest on PyPI on
10 Dec 2026. Read-only. The key is exchanged for a bearer token that `PersonalApiAuthenticator` caches in a file
and renews when less than an hour is left on it (library source, `auth.py`; v1's "24 hours" was not in the library
code). v1's per-athlete lock around the token file is kept. One 401 retries once with a fresh token (v1).

**Calls used (from the library's client):**

| Need | Call |
| --- | --- |
| New activities | `search_activities(start, limit, start_date, end_date)` |
| Original FIT | `download_activity(id)` (ZIP bytes; the `.fit` is taken out, as v1 `extract_fit`) |
| Sleep duration | `get_daily_sleep(day)`, `get_daily_sleep_summaries(start, end)` |
| Overnight HRV | `get_daily_hrv(day)`, `get_daily_hrv_summaries(start, end)` |
| Resting HR | `get_daily_summaries(start, end)` |
| Weigh-ins | `get_weight_measurements(start, end)` |
| HR zones and profile (2.1 zone check) | `get_heart_rate_zones()`, `get_user_profile_settings()` |

Body Battery, stress, VO2 max, fitness age and the other Garmin estimates are not fetched (brief: never used).
v1 fetched Body Battery and stress for display.

**Activities.** Fetched when the athlete opens the app or presses refresh (brief; no polling), one fetch per
athlete at a time. Each fetch searches the last 7 days, not only since the newest stored activity, so an activity
that synced to Garmin late is still found (**Choice:** 7 days, the span a watch is commonly left unsynced; new ids
only are stored). Every download has a status. A failed download stays `failed` and is retried on every later fetch;
Settings › Garmin shows it. v1 skipped those forever.

**Health, morning window.** v1's window is kept (JP's decision): from 06:00 to 10:00 in **the athlete's own time
zone** (v1 used the server's), every 15 minutes (v1), until each kind has arrived. Each kind is fetched on its own
(JP's decision): resting HR, HRV and weigh-ins do not wait for sleep. Opening the app outside the window also runs a
check if today is incomplete (v1 did the same).

**Re-asking missed days.** Each morning run also re-asks the last 7 days for any kind still missing, in one range
call per kind, to catch late watch syncs and failed fetches (JP's decision). **Choice:** 7 days, matching the 7-day
baselines in D2 sections 4 and 9. After that a day with no data stays blank and is shown as "no data from Garmin",
never estimated.

**Onboarding history.** When the key is saved, `sync` fetches 180 days of activities and health in the background,
health in 30-day range calls (v1's chunking). **Choice, with the reason:** fitness uses a 42-day time constant, so a
start value still weighs e^(−90/42) = 12% after v1's 90 days but e^(−180/42) = 1.4% after 180; CP from rides and
durability need 90 days of best efforts; the EF trend needs 12 weeks. Past activities get figures but no notes.

**Unknown, checked at the first real fetch:** the exact JSON field names in each health response (v1's parsing in
`sync.as_list`, `split_by_date` and `health.py` is the reference), whether Garmin limits how far back history goes,
and any rate limit (the library documents none). The first real responses are saved, with personal values replaced,
as test fixtures for `garmin`.

---

## 4. Logins and separate data

- Accounts are created by the admin with a one-time password; the athlete sets their own at first sign-in. There is
  no sign-up page or route at all (v1 had sign-up open by default).
- Passwords are hashed with scrypt from the Python standard library (v1 `security.py`). The session is a signed
  cookie (itsdangerous, v1) with its key in `/data`. Every form POST carries a CSRF token (v1).
- The admin flag covers shared settings only (Anthropic key, model, accounts). The admin sees no other athlete's
  activities, health or coach threads.
- **Separation by design:** the athlete id comes only from the session, never from a URL or form. Every interface
  function that touches athlete data takes `athlete_id` first, and every query filters on it. The table test
  checks every athlete table has the column. Garmin tokens and FIT files sit in per-athlete folders. The coach
  package is built from one athlete's data only.

---

## 5. Settings stored and encryption

Secrets (Garmin keys, the Anthropic key) are encrypted with Fernet (`cryptography`) using a key file created on
first start in `/data` (v1 `security.py`). No secret is in the code, the image or the repository (v1 rule).

---

## 6. Per-activity processing and the stored bundle (waiting on the D2 audit)

`sync` runs this for each new activity, then `trends.refresh_from()`:

1. `garmin` downloads the ZIP and saves the `.fit` (v1).
2. `activities.add_from_fit()`: `fit.read()` decodes it with Garmin's FIT SDK (`garmin-fit-sdk`, v1's reader).
   Decode errors are kept as notes; one bad file never stops the rest (v1). The parts and the 1-second streams are
   stored.
3. `analysis.process()` takes the athlete's values in force on the activity's day from `athletes`, the 7-day resting
   HR from `health`, and runs `science` in this order (D2 section numbers):
   1. timer-time series and pauses (2); NP, IF, TSS, VI, kJ for the ride, each lap and each effort (2);
   2. time in power and HR zones (3); TRIMP and session RPE (4);
   3. best efforts at 5 s, 1, 3, 5, 7, 12, 20, 60 min (5);
   4. CP and W′ in force: the tested CP from `athletes`, else CP from rides (7); W′ balance (7);
   5. the six effort detectors, repeats grouped into sets, the ride label (5);
   6. terrain on each effort from smoothed altitude; climbs from ClimbPro, else found by Garmin's rule (5);
   7. EF and decoupling on Power Z2 blocks of 20 minutes or more (6); durability (8);
   8. FTP and max HR signals (10).
4. The result is stored as one bundle with the values used and `processing_version`. A figure that cannot be worked
   out yet (TRIMP with fewer than 3 resting HR readings) is stored as waiting, never as zero, and filled in when the
   readings arrive.

Other sports get duration, HR zones, TRIMP and session RPE only.

**Reprocessing:** a new value with a start date in the past reprocesses that athlete's activities from that date;
raising `processing_version` reprocesses everything; late health fills waiting figures. Old activities otherwise
never move (v1 rule, D2 section 1). Comparisons with past rides read their stored bundles; nothing is recomputed for
a comparison (JP, 10 Dec).

**Choice:** `numpy` for the 1-second maths (rolling averages, best efforts, the effort search, W′ balance). A
5-hour ride is 18,000 samples, and the maximal-effort search runs over many durations; pure Python loops would make
reprocessing slow. It is the one new dependency.

**Bundle contents** (D2 section 12): sport and duration; ride figures; zones; TRIMP or why it is missing; RPE and
feel or that they are missing; efforts with time and distance into the ride, duration, power, NP, % of FTP and CP,
HR, cadence, gradient, W′ spent, kJ before; sets; climbs; best efforts; W′ balance low point and when; EF and
decoupling per block; durability rows; signals that fired; the ride label and a key for finding comparable rides
(sport, similar duration, label, lap or workout pattern). Each figure has a stable key (for example
`efforts.3.np`) that the coach must cite, as in v1.

**Checked on real rides when `analysis` is built** (D2 open points 5 and 6): the durability kJ/kg steps and the own
climb finder against ClimbPro on rides that have both. This needs FIT files from JP's and Sofia's data, which are on
JP's laptop folder; Claude reads them there.

---

## 7. Coach flow

### 7.1 What happens

1. **Get coaching** on an activity: RPE and feel boxes appear first if the FIT file lacked them (skippable), plus an
   optional note.
2. **Check call:** the coach returns either questions (each with what its answer would change) or goes straight to
   the note. The reply format is fixed with structured outputs.
3. **Answers**, then the **note call**. The note's figure keys are checked in Python against the package; a reply
   that cites a key that is not in the package, or breaks the format, is not saved, and the call is retried once
   (v1 checked and saved nothing; the one retry is a **Choice**).
4. **Conversation:** every later reply is a call with the same layout. A re-think saves a new note version.
5. **Coach page** (not about one activity) and **onboarding chat** use the same machinery with their own package:
   no activity part; onboarding ends with a profile the athlete confirms, saved in `athletes`.
6. **Home** asks `coach.needs_you()`: notes ready, replies, questions waiting.

### 7.2 What is sent, in order, and what is cached

Prompt caching matches the start of the request byte for byte, so the parts that change least go first
([Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)).

| Order | Part | Changes when | Cache breakpoint |
| --- | --- | --- | --- |
| 1 | House rules and the coaching-methods text (D2) | A new app version | Yes |
| 2 | The athlete: coach profile, goals, values in force with dates and methods | A value or the profile changes | Yes |
| 3 | The package: the activity bundle, comparable rides, load, mornings, signals, recent note summaries | New data | Yes |
| 4 | The thread so far and the new message | Every call | Automatic caching on the tail |

The package is built fresh for every call and stored with the message it produced (brief). It is rendered
deterministically (fixed order, no "now" timestamps in the cached parts) so an unchanged package is byte-identical.
Cache entries last 5 minutes by default, which covers check, answers and note on one activity; a reply days later
pays full price once. Cache reads cost about a tenth of fresh input on most models and a twentieth on Opus 5.5 and
Sonnet 5.5; writes cost 1.25 times (Anthropic, as above). The shortest prefix that caches on the current models is
512 tokens; part 1 alone is above that.

**Never sent:** Garmin's estimates, GPS tracks, 1-second records, the other athlete's data, keys, passwords, email
addresses (brief).

**What the coach saw:** each coach message links to its stored package, shown in readable sections with a raw-text
toggle, plus that call's token counts from `coach_calls`.

### 7.3 The model and the call settings

| Setting | Value | Why |
| --- | --- | --- |
| Model | `claude-opus-5-5` by default; admin can switch to `claude-sonnet-5-5` in Settings | Coaching judgement is the product, and the cost gap is small at two athletes (below) |
| Thinking | Adaptive (Opus 5.5 cannot turn it off) | Anthropic model docs |
| Effort | Check call `medium`, note `high`, replies `medium`, onboarding `medium` | v1's settings (`coach_api.EFFORTS`); Opus 5.5's default is `medium`, so each is set explicitly |
| Output | Structured outputs (`output_config.format`) with Pydantic models | v1 used structured JSON replies |
| Streaming | On, as v1 | Long replies at high effort |
| Refusals | Server-side fallback, `fallbacks: "default"` | A refused call falls back instead of failing |
| Errors | v1's table: credit run out, key refused, spend limit reached, rate limit, overload | `coach_api.classify()` |

**Prices (Anthropic, Dec 2026):** Opus 5.5 $4 in / $20 out per million tokens, cache reads $0.20; Sonnet 5.5 $2 /
$10, cache reads $0.10. **Estimate, not measured:** about 12,000 tokens in and 3,000 out per call puts a call near
$0.11 on Opus 5.5 and $0.05 on Sonnet 5.5 before caching; three calls a ride and 32 rides a month for two athletes
is roughly $10 against $5 a month. 2.0 logs real token use per call, so this is replaced by measured figures after
the first rides.

**No spending cap in the app** (JP, 10 Dec). When Anthropic refuses for credit or a spend limit, the coach pauses
with a plain message and everything else keeps working (v1 behaviour, brief).

---

## 8. Background work

One process (uvicorn, one worker, as v1) runs a small background thread started by `sync`:

| Job | When |
| --- | --- |
| Morning health per athlete | Every 15 min, 06:00 to 10:00 athlete-local, until complete; re-asks the last 7 days |
| Activities | On app open or refresh only |
| Pending FIT downloads | With every activity fetch |
| Onboarding history | Once, when the key is saved |
| Database backup | Nightly at 03:00, keep the newest 30; made on start if the night was missed (v1 `backup.py`) |

One process is enough for two people, and it keeps the per-athlete locks in memory (v1 relied on the same).

---

## 9. ZimaOS deployment

Kept from v1, which runs on JP's ZimaOS server today:

- Image `ghcr.io/jryds/cyclotron-coach`, built and pushed by GitHub Actions after the checks pass; Python 3.12 slim;
  runs as an unprivileged user after fixing `/data` ownership (v1 `Dockerfile`, `entrypoint.sh`).
- `docker-compose.yml` with the `x-casaos` block ZimaOS reads, volume `/DATA/AppData/cyclotron-coach:/data`,
  health check on `/healthz`, `restart: unless-stopped`.
- **Choice:** port 8743, so v1 on 8742 keeps running until 2.0 is in use.
- `/data` holds the database, `fit/`, `tokens/`, `backups/`, the encryption key and the session key.
- Updating: JP presses update in ZimaOS after the GitHub build finishes (v1 routine).

---

## 10. 2.1 to 2.3 in outline

- **2.1** `suggestions` reads signals from `analysis` and `trends` (D2 section 10) and offers changes; an accepted
  one is written by `athletes.add_value()` with its method and date, then `analysis.reprocess_from()`. The weekly
  summary is a `coach` thread kind. The zone check reads Garmin's HR zones through `garmin`.
- **2.2** `plan` stores goals, phases, weeks, sessions and workouts, with versions; `coach` proposes changes through
  `plan`'s interface and nothing changes without the athlete's yes; `sync` matches finished rides to sessions.
- **2.3** `connect` holds the python-garminconnect session (encrypted) and v1's job queue for send, move and remove;
  `sync` runs the queue. If the library breaks, 2.2 still works and workouts are copied by hand (brief).

None of these needs a 2.0 interface to change; each adds one module in its own layer.

---

## 11. For JP to decide: v1 features not in this design

These existed in v1 and are not in the brief or D2. They are left out, not cut silently; say if any should come back.

1. VO2 max estimate from best 5-minute W/kg (v1 `vo2max.py`, Sitko 2021).
2. Workout execution scoring against planned steps (v1 `execution.py`); 2.2's ride-to-session matching covers part.
3. Weekly flag messages from Python rules (v1 `flags.py`); the 2.1 weekly summary covers the same ground.
4. Maps (v1 used MapTiler); the brief keeps maps in Garmin.
5. Body Battery, stress, Garmin's HRV status and sleep score on screen (brief: never used).
6. The "Estimated FTP" tile at 95% of the best 20 minutes in 6 weeks (v1 `card_training.py`); 2.1 suggestions
   replace it.

## 12. Unknowns and when they are checked

| Unknown | Checked |
| --- | --- |
| Garmin health response field names, history depth, rate limits | First real fetch; saved as fixtures |
| The Garmin Connect activity link opens the app or the website | On the phone, in 2.0 |
| Durability steps and own climbs against ClimbPro | On JP's and Sofia's rides, when `analysis` is built |
| Real token use and cost per call | From `coach_calls` after the first coached rides |
| D2 changes from the v1 processing audit | When the D2 thread reports; sections 6 and 7 updated |

## Sources

v1 code at commit 1237691: `app/garmin.py`, `app/sync.py`, `app/config.py`, `app/security.py`, `app/backup.py`,
`app/coach_api.py`, `app/coach_timeline.py`, `app/activity_store.py`, `Dockerfile`, `docker-compose.yml`,
`entrypoint.sh`, `requirements.txt`. Library source: `garmin-connect-personal-api-python` 1.1.0 (`client.py`,
`auth.py`, README); `import-linter` 2.17 (`contracts/layers.py`, `private_modules.py`, `protected.py`). Anthropic:
[models and pricing](https://platform.claude.com/docs/en/about-claude/models/overview),
[prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Inputs: the v2 product brief,
D2 `docs/d2/`, the v1 write-up.
