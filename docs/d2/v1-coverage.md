## v1 coverage check

Every file in v1 (JRyds/cyclotron at v1.1.1) checked against this methodology on 10 Dec 2026. "Screens or plumbing" means the file only draws pages, stores or fetches data, or runs the server: it holds no figure or coaching rule. Those belong to D3, not D2.

### Figures and data preparation

| v1 file | What it does | In D2 |
| --- | --- | --- |
| `timeline.py` | Turns records into a per-second series on timer time: pauses, carry-forward, half-data rule | Section 17 |
| `processing.py` | Works out every ride's figures once, with the values in force that day | Sections 1, 2 and 12 (stored bundle) |
| `metrics.py` | NP, best efforts, EF, drift, durability, last-hour durability, max HR over 5 s, HR minutes | Sections 2, 5, 6, 8 and 10 |
| `zones.py` | Power and HR zone edges; coasting at 0 W | Section 3; coasting in section 12 |
| `activity_zones.py` | Time-in-zone rows and power-curve periods for the screen | Section 3; screens for D3 |
| `load.py` | Per-second Banister TRIMP; waits for resting HR | Section 4 (now a 7-day resting HR) |
| `ride_parts.py` | Hard efforts, tempo and sweet spot blocks, sprints, repeats, ride label, energy split, test laps | Sections 5 and 7 |
| `steady_blocks.py` | Z2 and quality steady blocks | Sections 5 and 6 |
| `sections.py` | Ride timeline: climbs, rises, descents, flats, stops; thirds or hours | Section 5 (Ride timeline) |
| `coach_timeline.py` | Words the timeline as figures for the coach | Section 5; coach text "Reading the activity" |
| `execution.py` | Workout execution score and ERG completion | Section 14 |
| `data_profile.py` | Records, coverage, typical rides, aerobic trend, capacity, load, recovery norms, technique | Section 13 |
| `progress.py` | Estimated FTP, watts at set HR, EF and durability series, power curve (30/90/365 days) | Sections 13 and 16; estimated FTP is a decision for JP |
| `trends.py` | Daily load, bands, fitness line, recovery, sleep and weight markers, training breaks | Sections 9 and 16 |
| `intensity.py` | Three intensity bands and target ranges per chosen mix | Section 16 |
| `tag_check.py` | Checks easy and endurance labels against HR; off days | Section 16 |
| `suggestions.py` | FTP raise (20 min at 95%, 3% above) and max HR raise (chest strap, 5 s) | Section 10 |
| `flags.py` | Nine Home flag rules and their limits | Section 15 |
| `vo2max.py` | Cycling VO2 max from best 5-minute W/kg (Sitko 2021) | Section 13 |
| `ftp.py` | Dated FTP; tests set it even if lower; no FTP means no effort detection | Sections 1 and 10 |
| `athlete_profile.py` | Dated max HR and weight; Z2 midpoint for set HR; weigh-ins | Sections 1 and 16 |
| `activity_log.py` | Tags, notes, RPE and feel boxes, test labels | Sections 4 and 16 |
| `health.py` | Garmin's daily health readings | Section 9 (estimates excluded) |
| `garmin_figures.py` | Garmin's server-side activity figures | Not used: Garmin estimates are excluded; raw sensor data comes from the FIT file |
| `activity_store.py` | Stores each session's figures; RPE stored × 10 | Sections 4 and 12 |

### Coach

| v1 file | What it does | In D2 |
| --- | --- | --- |
| `prompts/coach_notes_v11.md` | How the coach asks, reads a ride and writes a note | Coach text: Asking, Reading the activity, How you write, Never |
| `prompts/coach_flags_v2.md` | How the coach words a Home flag | Coach text: Flags on Home |
| `docs/ref/coaching-methods.md` | Methods reference, never sent to the coach | Re-checked and replaced by this doc |
| `coach_package.py` | Builds the compact package: figures, recent and same-workout rides, notes, flags, settings | Section 12 |
| `coach_notes.py` | Question round, then the note; one note per activity | Coach text: How a conversation runs |
| `coach_messages.py` | Questions and answers per activity | Coach text: How a conversation runs |
| `profile.py`, `profile_models.py` | Coach profile; coach settings (input level, detail, encouragement) | Section 12 (coach settings) |
| `onboarding.py` | Chat at first login; asks for 5 and 20-minute efforts | Brief settled a form instead; tests in section 10 |
| `coach_api.py` | Calls the Claude API | Screens or plumbing (D3) |

### Planning and workouts (release 2.2 and 2.3)

| v1 file | What it does | In D2 |
| --- | --- | --- |
| `workouts.py` | Workout model; targets stored as % of FTP or max HR | Section 14 reads targets; model for D3 |
| `plan.py` | Planned sessions, moves, matching rides to sessions | Section 11; matching for D3 |
| `connect_delivery.py`, `workout_fit.py` | Sending workouts to Garmin | Release 2.3, D3 |
| `calendar_notes.py`, `calendar_view.py` | Calendar notes and view | Screens or plumbing (D3) |

### Screens or plumbing (no figure or coaching rule)

`__init__.py`, `activity_data.py`, `activity_format.py`, `activity_page.py`, `backup.py`, `card_health.py`, `card_pages.py`, `card_parts.py`, `card_training.py`, `cards.py`, `config.py`, `db.py`, `display.py`, `fit_reader.py`, `fit_schema.py`, `fit_store.py`, `garmin.py`, `icons.py`, `main.py`, `maps.py`, `report_chart.py`, `scheduler.py`, `security.py`, `sport_display.py`, `sync.py`, `views.py`, `web.py`, `routes/` (8 files), `tools/` (FIT schema writer, effort sweep), `reference/` (bodyweight exercise names). The card files only draw figures listed above.
