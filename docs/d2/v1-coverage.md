## v1 coverage check

Every file in v1 (JRyds/cyclotron at v1.1.1, commit 1237691) checked against this methodology on 10 Dec 2026, then re-checked line by line after Antigravity's audit the same day. "Annex" means `v1-rules-carried.md`, which holds v1's exact rules (Part C) and every named constant (Part D). "Screens or plumbing" means the file only draws pages, stores or fetches data, or runs the server, with no figure or coaching rule; those belong to D3.

### Figures and data preparation

| v1 file | What it does | Where v2 holds it |
| --- | --- | --- |
| `timeline.py` | Per-second series on timer time: pauses, carry-forward and its resets, files cut short, half-data rule, stops (3 min, 1 km/h, 60 s join) | Section 17; annex C.1 |
| `fit_reader.py` | Reads FIT: merges `hr` messages, synthetic session for cut files, Edge/Epix timestamp fix | Annex C.1 |
| `processing.py` | Works out every ride once with values in force; indoor, chest strap, smart trainer, ERG; settings frozen; whole-ride EF and drift; intensity bands with coasting, Below Z1, Above max; HR-only label; multisport per session | Sections 1, 2, 6, 12, 14; annex C.1-C.3 |
| `metrics.py` | NP (from 30 s), IF and TSS, best efforts (18 durations), drift, durability, last-hour durability (5 minutes per window), max HR over 5 s, HR minutes, percentiles | Sections 2, 5, 6, 8, 10, 16; annex C.2 |
| `zones.py` | Power Z1-Z7 (55/75/90/105/120/150%), HR Z1-Z5 plus Below Z1 and Above max, half-up edges, edge goes higher, names | Section 3; annex C.3 |
| `activity_zones.py` | Time-in-zone rows and power-curve periods for the screen | Section 3; screens for D3 |
| `load.py` | Per-second TRIMP, skips missing HR, blank without sex, locked once filled | Section 4; annex C.4 (7-day resting HR: annex Part B 2) |
| `ride_parts.py` | Hard efforts, tempo and sweet spot blocks, sprints, base, suggested label, breakdown line, repeats max(30 s, 25%), energy split, test lap (±10%, highest power) | Sections 5, 7, 16; annex C.5 |
| `steady_blocks.py` | Z2 and 76-105% blocks, from minute 2, 90% HR, watts per beat | Sections 5, 6; annex C.6 |
| `sections.py` | Ride timeline: climbs, rises, short drops, descents, flats, stops; 37.45% cap; flat-end trim; ClimbPro overlap; indoor fallback; per-section figures | Section 5 (Ride timeline); annex C.7 |
| `coach_timeline.py` | Words the timeline; ClimbPro start/complete pairing; runs, hikes and walks with pace and steps per minute; none for multisport | Sections 5 and 12 (no note for multisport); annex C.7, C.1.10; coach text "Reading the activity" |
| `execution.py` | Execution score (3 s power, 1 s HR, spin-up, missing seconds count) and ERG completion | Section 14; annex C.8 |
| `data_profile.py` | Records, coverage, typical rides, aerobic trend, capacity, load, 60-day recovery norms, technique, `as_of` | Section 13; annex C.12 |
| `progress.py` | Estimated FTP, watts at set HR (5 HR minutes, straight-line fallback), suggested set HR, direction arrows, power curve (30/90/365 days), stale fallback | Section 16; annex C.11; estimated FTP: Decided by JP 2 |
| `trends.py` | Daily load, usual load (49 days), bands, fitness line, recovery, sleep and weight markers, training breaks (kinds, joining, 6-day shift) | Sections 9, 16; annex C.4, C.11 |
| `intensity.py` | Three bands and target ranges per mix; power zones with power and FTP, otherwise HR zones | Section 16; annex C.11 |
| `tag_check.py` | Easy and endurance labels against HR; needs FTP; first cycling session; blocks coaching until answered | Section 16; annex C.11 |
| `suggestions.py` | FTP raise (from FTP start date), max HR raise (any sport), no repeats, applies from acceptance, Garmin copy reminders | Section 10; annex C.9-C.10 |
| `flags.py` | Nine flag rules, input-level gating, limits and repeat thresholds per rule | Section 15; annex C.13 |
| `vo2max.py` | Cycling VO2 max from best 5-min W/kg, each ride's own weight, 42 days | Section 13; annex C.11 |
| `ftp.py` | Dated FTP; tests set it even if lower; no FTP means no efforts; 2-point CP; Garmin copies | Sections 1, 7, 10, 16; annex C.9 |
| `athlete_profile.py` | Dated max HR and weight; weigh-ins; sex and date of birth; Z2 midpoint; weight never filled backwards | Sections 1, 16; annex C.9 |
| `activity_log.py` | Labels (incl. group, gran fondo, brevet, commute), notes, RPE 1-10, five feel choices, test labels and their removal, off day, keep label per label | Sections 4, 5, 16; annex C.9 |
| `health.py` | Garmin's daily health readings | Section 9: resting HR, HRV, sleep hours, overnight HR, breathing rate and steps sent to the coach (overnight HR, breathing rate and steps are a v2 addition); stress left out (annex Part B 11); estimates left out: Decided by JP 1 |
| `garmin_figures.py` | Garmin's server-side activity figures | Moving time, food and drink eaten carried (annex C.2.7); Garmin's estimates not used: training load, moderate and vigorous intensity minutes, Body Battery change, sweat loss, resting calories, Training Effect label |
| `activity_store.py` | Stores each session's figures; steady ride (VI 1.1); settings used; manual laps; gear and position changes; share above FTP; L/R balance decoding; RPE stored × 10 | Sections 4, 6, 12; annex C.2 |

### Coach

| v1 file | What it does | Where v2 holds it |
| --- | --- | --- |
| `prompts/coach_notes_v11.md` | How the coach asks, reads a ride and writes a note | Coach text: Who you are, How a conversation runs, Asking, Reading the activity, How you write, Never (every rule, checked line by line; wording changed only as annex Part B 17) |
| `prompts/coach_flags_v2.md` | How the coach words a Home flag | Coach text: Flags on Home |
| `docs/ref/coaching-methods.md` | Methods reference, never sent to the coach | Re-checked and replaced by this doc; its coaching knowledge is section 18 and coach text "More coaching knowledge" (two errors in it corrected). Its terms "ATL/CTL/TSB" and "Garmin Z2" are replaced by fitness/fatigue/form and Power Z2/HR Z2 |
| `coach_package.py` | Package: figures, comparable (no length filter), last comparable (90%), same workout, history, conversation, memory, day, conditions; multisport skipped | Section 12; annex C.14 (same workout: C.14.10; W′ used: C.14.9; standing % and L/R balance: C.14.7 and section 13) |
| `coach_notes.py` | Question round, then the note; reply checks; tag needed first; staleness | Coach text: How a conversation runs; annex C.15 and Part E 21; tag needed first: annex Part B 9; v2 replies after the note: annex Part B 7 |
| `coach_messages.py` | Questions and answers per activity; last 5 threads; 2,000 characters; break messages left out | Section 12; annex C.14 |
| `profile.py`, `profile_models.py` | Coach profile (12 sections), coach settings with their 9 options and defaults, no managed figures in the profile, note style | Section 12; annex C.16 |
| `onboarding.py` | Chat at first login; 5 and 20-minute efforts; Garmin zones as %; personal information rule | Section 10; annex C.16 and Part E 23; form for the figures plus chat for goals and context, birth date included: annex Part B 13 |
| `coach_api.py` | Calls the Claude API | Screens or plumbing (D3) |

### Planning and workouts (release 2.2 and 2.3)

| v1 file | What it does | Where v2 holds it |
| --- | --- | --- |
| `workouts.py` | Workout model; targets as % (30-300% FTP, 50-100% max HR), half-up; 3-minute steps without ERG; 2,000 W Z7 ceiling | Section 14 reads targets; annex C.17; model for D3 |
| `plan.py` | Planned sessions, moves, matching rides to sessions, label copied to the matched ride | Label copy: section 5 (Ride label) and annex C.5.10; matching and session rules: annex Part E 25 (release 2.2, D3). (Section 11 is season planning, which v1 did not have) |
| `connect_delivery.py`, `workout_fit.py` | Sending workouts to Garmin; "other" steps sent as type 7; no Garmin zone numbers | Annex C.17 ("other" steps sent to Connect as type 7, C.17.4) and Part E 26; release 2.3, D3 |
| `calendar_notes.py`, `calendar_view.py` | Calendar notes and view | Screens or plumbing (D3) |

### Files that hold figures for screens

| v1 file | What it computes | Where v2 holds it |
| --- | --- | --- |
| `web.py` | 2-point CP and W′ from the 5 and 20-min tests (`cp_figures`) | Section 7; annex C.9.4 |
| `cards.py` | Home cards; 7-day resting HR with no minimum | Annex Part B 14 (one 7-day figure, 3 readings) |
| `card_training.py` | Load, intensity, aerobic, FTP and VO2 max pages; 15-duration records; W/kg from weigh-ins and typed weight; 1-year intensity sums; load against usual | Sections 13, 16; one 21-duration list (annex Part B 3); screen figures: annex Part E 30 |
| `card_health.py` | Health pages (overnight HR, SpO2, respiration, sleep need, steps, weight) | Annex C.18 and Part E 30, left out (Decided by JP 3) |
| `sport_display.py` | Running-dynamics colour bands | Annex C.18, left out (Decided by JP 3) |
| `activity_page.py`, `activity_data.py` | Gear ratios and times, standing and seated time, W′ used as kJ and % of W′, Rally power phase angles, strength volume and rest, battery-low marks | Annex C.18 and Part E 30, left out (Decided by JP 3); standing %, L/R balance and W′ used go to the coach (annex C.14.7, C.14.9, section 13) |
| `routes/pages.py` | W′ used %, RPE 1-10 and device first, coaching held on open tag checks, test label removal, break kinds | Sections 4, 7, 16; annex C.9, C.11, C.14.9 (W′ used %) |
| `routes/settings.py`, `routes/profile.py` | Spin-up 0-60 s forward only; FTP 30-600 W, set HR 60-200 bpm and max HR 120-230 bpm entry limits; ERG setting forward only | Section 14; annex C.8, C.1.9 (ERG forward only), Part D and Part E 28 |
| `display.py` | Half-up rounding for every stored and shown figure; never "−0.0" | Annex C.2.8 |
| `migrations/` (22 files) | Tables and views: flag rules with levels, weight view, zone shares, watts per beat, spin-up default 0 | Annex Part D (migrations sections), C.8.3 (spin-up default 0), C.13 and Part E; schema for D3 |

### Screens or plumbing (no figure or coaching rule)

`__init__.py`, `activity_format.py`, `backup.py`, `card_pages.py`, `card_parts.py`, `config.py`, `db.py`, `fit_schema.py`, `fit_store.py`, `garmin.py`, `icons.py`, `main.py`, `maps.py`, `report_chart.py`, `scheduler.py`, `security.py`, `sync.py` (fetching; its Garmin sport mapping is annex C.1.8 and weigh-in import C.9.2), `views.py`, `routes/accounts.py`, `routes/calendar.py`, `routes/onboarding.py`, `routes/workouts.py`, `routes/__init__.py`, `tools/` (`fit_schema.py` FIT schema writer, `fit_profile.py` FIT profile reader, `effort_sweep.py` compares coach replies at the Claude API's low, medium and high effort levels), `reference/` (Garmin's bodyweight exercise names).
