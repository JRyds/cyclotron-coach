# v1 rules carried into v2 (D2 annex)

Dec 10, 2026. Read from v1 (JRyds/cyclotron) at v1.1.1, commit 1237691, file by file. Every rule here was checked
against the code line named, not taken from a review.

## Part A. How to read this

- D3 builds every rule in Part C and every constant in Part D exactly as v1 had it, unless Part B lists a
  deliberate change. Nothing is dropped by leaving it out of the methodology tab: the methodology tab says what each
  figure means and how the coach uses it; this file holds v1's exact working.
- Where the methodology tab and this file differ, Part B says which wins and why. If Part B is silent, this file
  wins and the methodology tab is wrong: report it.
- "Display only" marks a figure v1 showed on a screen but never sent to the coach. Those are listed in Part C.12 for
  JP to decide, because the brief has no ride display page.

## Part B. Deliberate changes from v1

Each is either decided by JP or a v2 addition on top of v1. None removes a v1 rule.

| # | Area | v1 | v2 | Why / who decided |
| --- | --- | --- | --- | --- |
| 1 | NP | Garmin's NP from the FIT session (`processing.py:197`) | App computes NP itself, from 30 s, pauses the intervals.icu way | JP, 10 Dec (v1 findings decision 1) |
| 2 | TRIMP resting HR | That day's Garmin resting HR, locked on first fill (`load.py:12-14, 61-95`) | Mean of the 7 days ending that day, at least 3 readings; locked once computed (old activities never move); no sex set means blank, as v1 | JP's Gemini audit found single-day RHR noisy; Buchheit 2014 |
| 3 | Best-effort durations | 18 (`metrics.py:29`); 15 on the FTP card (`card_training.py:30`) | One list everywhere: v1's 18 plus 3, 7 and 12 min (21) | 3/7/12 feed CP from rides; one list stops the card and the profile disagreeing |
| 4 | CP and W′ | 2-point from the 5 and 20-min test efforts (`ftp.py:103-110`, `web.py:113-121`) | v1's 2-point kept, plus the 3/7/12-min CP test and CP from rides (3/7/12 of 90 days) | Addition (JP: keep CP testing, it feeds durability) |
| 5 | Efforts | Hard efforts, tempo/sweet spot blocks, sprints (`ride_parts.py:120-160`) | v1's three detectors unchanged (they still label the ride), plus CP-model maximal/sustained efforts (GoldenCheetah) and matches (Allen) | Addition (JP: find efforts on any terrain) |
| 6 | EF and decoupling | Whole ride (`processing.py:202, 221`), shown with "not a steady ride" when VI > 1.1 | Whole ride kept as v1, plus EF and decoupling per Power Z2 steady block of 20 min or more | Addition: whole-ride figures are noisy on mixed rides |
| 7 | Conversation | One question round, then one note; no replies after it (`coach_notes.py:56-60`) | Question round, note, then the athlete can reply and the coach answers | Product brief, approved by JP |
| 8 | Coach trigger | Note written automatically after sync | Written when the athlete presses Get coaching | JP, 10 Dec (brief) |
| 9 | Untagged rides | No note until the ride is tagged (`coach_notes.py:6`) | Get coaching asks for the label first, pre-filled with the suggested one | Same rule, fits the button |
| 10 | Spending | Console limits only | No app-side cap or billing | JP, 10 Dec |
| 11 | Body Battery, Sleep Score, stress | Stored and shown (`health.py`) | Not used or shown (Garmin estimates) | JP, 10 Dec |
| 12 | Estimated FTP | On Home (`progress.py`) | Kept on Home, labelled "from rides", next to the real FTP | JP, 10 Dec |
| 13 | Onboarding | Coach chat collects figures | Plain form for FTP, max HR, weight; coach chat for goals and context | JP, 10 Dec (v1 findings decision 4) |
| 14 | Home resting HR | 7-day average with no minimum (`cards.py:85-94`) | The same 7-day figure as TRIMP (3 readings or more), so Home and load never disagree | Removes a second, conflicting figure |
| 15 | Fitness/fatigue/form | Not in v1 (v1 had load against usual) | Added on TRIMP (42/7); v1's load against usual kept | Addition |
| 16 | Morning readings to the coach | Resting HR, HRV, sleep hours (`coach_package.py:55-59`) | Also overnight average HR, overnight breathing rate and steps, each against usual | JP, 10 Dec: health data should help explain HR running hot (sleep loss raises RPE, lowers endurance) |

## Part C. Rules by area

### C.1 Ride data preparation (`timeline.py`, `fit_reader.py`, `sync.py`, `processing.py`)

1. Timer events: start = 0; stop = 1, 4, 8, 9 (stop, stop_all, stop_disable, stop_disable_all). If the file's
   first timer event is a stop, the ride counts as running from the first record. A file never stopped runs to
   max(last record + 1, last start + 1).
2. Carry-forward: between records the last value carries on (smart recording), but it resets to none across a pause
   and when a record arrives with that field missing. A missing field is no data, never zero.
3. A window or whole-series average counts only when at least 50% of its seconds have data (`MIN_COVERAGE`).
4. Stops: a timer pause, or speed under 1.0 km/h, lasting 180 s or more. Stops with under 60 s of moving between
   them join into one (`STOP_MIN_S`, `STILL_KPH`, `JOIN_GAP_S`).
5. Garmin's separate `hr` messages (HR strap memory) are merged into the records.
6. A truncated file with no session gets a synthetic session from its records.
7. Edge/Epix session timestamp bug: when `timestamp == start_time`, the end is
   max(timestamp, start_time + ceil(total_elapsed_time)).
8. When no FIT file is available, sport comes from Garmin's `typeKey`, mapped to (sport, sub_sport, indoor).
9. Indoor = sub_sport indoor_cycling or virtual_activity. Chest strap = an ANT/BLE HR device in `HR_DEVICES`.
   Smart trainer = a device in `SMART_TRAINERS`. ERG = indoor and smart trainer and the athlete's ERG setting on and
   a workout followed. `trainer_mode` and `spin_up_s` are frozen the first time a ride is processed
   (`settings_used`), so later setting changes never move old rides.
10. Multisport files are processed per session. The coach note, timeline and package skip multi-session activities
    (`coach_package.supported`, `coach_timeline` returns none).
11. Cycling sessions without power (or all 0 W) still get `base` and `suggested_tag` from HR.

### C.2 Ride figures (`metrics.py`, `processing.py`, `activity_store.py`)

1. NP needs 30 s or more of data (`>= 30`). IF = NP ÷ FTP; TSS from timer time. No FTP: no IF, TSS, power zones or
   efforts (`ftp.py:11`).
2. Max HR over 5 s: a 5 s window counts when at least 3 of its 5 seconds have HR (50% rule).
3. HR minutes (`hr_minutes`): timer time cut into whole 60 s blocks (a trailing part under 60 s is dropped). A
   block counts when it has at least 50 s of non-zero HR and at least 30 s of power; HR and power rounded to whole
   numbers. These blocks feed watts at set HR, last-hour durability and suggested set HR.
4. Percentiles (recovery norms) use linear interpolation: position = (n − 1) × share.
5. Steady ride: VI 1.1 or less (`STEADY_VI`). Whole-ride drift is shown with "not a steady ride, treat with care"
   above that.
6. Stored per ride: manual laps (lap trigger "manual"), gear changes, position changes, stand count, share of work
   at or above FTP, settings used, left/right balance decoded from Garmin's bitmask.
7. Garmin activity figures that are not estimates: moving time (`movingDuration`, sent to the coach as Moving
   Time), food eaten (`caloriesConsumed`, Garmin stores kJ: ÷ 4.19 for kcal) and drink (`waterConsumed`, ml), both
   typed by the athlete in Garmin. Carried.

### C.3 Zones (`zones.py`)

1. Power: Z2 to Z7 start at 55, 75, 90, 105, 120 and 150% of FTP (Garmin's default 7-zone model); Z1 from 1 W;
   0 W is coasting; Z7 has no top. Names: Active Recovery, Endurance, Tempo, Threshold, VO2 Max, Anaerobic,
   Neuromuscular.
2. HR: Z1 to Z5 start at 50, 60, 70, 80, 90% of max HR. Below 50% is "Below Z1" (0); above max HR is "Above max"
   (6). Garmin's names: Warm Up, Easy, Aerobic, Threshold, Maximum.
3. Edges: figure × % rounded half-up in whole numbers, ((figure × pct × 2 + 100) // 200), as Garmin's own files
   show. A reading equal to a floor goes in the higher zone. Ranges shown end one below the next floor.
4. All-zero power gives no power zones.
5. Intensity bands (`processing.bands`): low = power Z1-2 including coasting (or HR Below Z1 to Z2); middle =
   Z3-4; high = Z5 and up (HR includes Above max).

### C.4 Load (`load.py`, `trends.py`)

1. TRIMP skips seconds with 0 or no HR; rounded to 1 decimal; none without max HR, resting HR or sex.
2. Usual load = average week of the 6 weeks before the last 7 days; blank until 49 days of history. Activities
   without TRIMP add 0 to the 7-day load.

### C.5 Efforts, ride label, repeats (`ride_parts.py`)

1. Hard efforts: forward 30 s power at 95% of FTP or more, runs merged across gaps under 20 s, 60 s or more. Kind
   by average power: threshold 95-105%, VO2 max 106-120%, anaerobic over 120%.
2. Tempo and sweet spot blocks: forward 60 s power at 76-94% of FTP, outside hard efforts, gaps under 30 s merged,
   3 min or more; sweet spot when the average is 88% or more, otherwise tempo.
3. Sprints: forward 5 s power at 200% of FTP or more; a run of windows starting a..b covers a..b+4; gaps under 5 s
   merged; 5-30 s; never on seconds another effort took.
4. Rolling windows count only with 50% data, else 0 (never meets a threshold).
5. Base (rest of the ride, outside efforts, not coasting): 30 s power zone of each second (HR zone without power);
   the most common zone, if it holds 50% or more: Z1 or below = Easy, Z2 = Steady Z2, Z3 = Tempo; otherwise Mixed.
   "Mixed" is a base description only, never a label.
6. Suggested label: check anaerobic, VO2 max, threshold, sweet spot, tempo in that order; a kind wins when its total
   time reaches 60 / 180 / 300 / 600 / 600 s and it has structure (one effort of 10 min or more, or 2 or more
   efforts all within 25% of their median length). If unstructured hard efforts exist: no suggestion (the athlete
   knows). Otherwise Easy (base Easy) or Endurance (base Steady Z2). Sprints alone don't block Easy or Endurance.
   Never suggests tests, group, gran fondo, brevet or commute.
7. Breakdown line: e.g. "Steady Z2 2 h 05 with 5 × 4 min VO2 max". Repeats are written "n × m" when every length is
   within max(30 s, 25% of the median), otherwise "n efforts (shortest-longest)".
8. Energy split: time and kJ below and at/above FTP, share of work above FTP, kJ above CP, most W′ used (differential
   W′ balance) when CP and W′ exist.
9. Test lap: the manual lap within ±10% of the test length with the highest average power.
10. A planned workout's label is copied onto an untagged ride matched to it (`plan._take_tag`).

### C.6 Steady blocks (`steady_blocks.py`)

1. 30 s centred power (15 s before, 14 after), counting with 50% data.
2. Two detectors: Power Z2, and one quality band 76-105% of FTP. A stretch ends after more than 30 s out of band.
3. Average power and HR measured from 120 s into the block to its end. HR must cover 90% of those seconds, so rides
   without HR have no blocks.
4. Quality level from the measured average: sweet spot 88-94%, threshold 95-105%, tempo otherwise (76-87%).
5. Shortest: Z2 10 min, tempo and sweet spot 3 min, threshold 5 min.
6. Watts per beat = average power ÷ average HR, stored per block.

### C.7 Ride timeline and sections (`sections.py`, `coach_timeline.py`)

1. Elevation every 10 m of moving distance; 3 m turning points. Climb 20 m or more at 3% or more; rise 10 m or
   more; short drop 10 to under 20 m down; descents the same downhill; smaller bumps stay in flat/rolling.
2. Flat ends trimmed: a climb starts where the next 3 m come at 3% or steeper (within 100 m) and ends where the last
   3 m did. Gradients steeper than 37.45% (steepest road on record) are elevation noise and rejected. Legs are
   subdivided recursively.
3. ClimbPro: a start event (1) paired with the next complete event (2), ignoring climb number and category. Own
   climbs and rises overlapping a ClimbPro climb are dropped; descents and drops are trimmed.
4. Stops become "stop" sections only outside terrain features.
5. Indoors or with no altitude: laps when there is more than one, else steady/unsteady blocks (earlier block wins
   an overlap), else one "whole" section.
6. Per section: HR at start and end = mean of first and last 10 s; cadence without zeros; NP only for 300 s or
   more; drift for cycling sections of 1200 s or more (climbs included); peak 5 s; speed; temperature; W/kg; power
   zone. Section averages do not apply the 50% rule.
7. Runs, hikes and walks get a timeline too: pace in mm:ss /km, cadence = (cadence + fractional cadence) × 2 steps
   per minute.

### C.8 Workout execution (`execution.py`, `routes/settings.py`)

1. Counted steps: intensity active (0) or interval (5) only.
2. Every power target type (power, 3 s, 10 s, 30 s, lap) is scored on 3 s trailing power; HR targets on 1 s HR.
3. Spin-up: the athlete's setting, 0-60 s, default 0, applies forward only.
4. Seconds with no sensor value stay in the denominator. Zone targets: in that zone; custom ranges: both ends in.
5. Score band uses the rounded %.
6. ERG completion: none if any step is untimed or a repeat type; planned = all steps (warm-up, cool-down and rest
   included); not capped at 100%.

### C.9 Athlete values (`ftp.py`, `athlete_profile.py`, `activity_log.py`, `routes/pages.py`)

1. FTP, max HR and CP: rides before the first entry use the first entry. Weight: none before the first entry (nothing
   filled backwards).
2. Weight = latest of Garmin Connect weigh-ins (imported automatically; 0 in body-composition fields means none)
   and typed weight; newer wins; each day's last weigh-in counts.
3. Test labels: "20-minute test" sets FTP to 95% of the best 20 min, even if lower; "5-minute test" sets the
   5-minute baseline. A test label is refused on a ride without 20 (or 5) min of power. Removing the label deletes
   the test and brings back any typed FTP for that day.
4. CP from tests: CP = (P20 × 1200 − P5 × 300) ÷ 900; W′ = (P5 − CP) × 300.
5. Set HR = middle of HR Z2 = (Z2 floor + Z3 floor + 1) // 2; the athlete can override; past days keep the set HR
   they were written with.
6. Garmin copy check: the FIT file's threshold power and max HR are read only to remind the athlete to copy
   CycloTron's values into Garmin. Never used as values.
7. Labels: Training (easy, endurance, tempo, sweet spot, threshold, VO2 max, anaerobic, 5-minute test, 20-minute
   test) and Rides and events (group, gran fondo, brevet, commute).
8. RPE typed 1-10; feel one of Very weak 0, Weak 25, Normal 50, Strong 75, Very strong 100. Typed values never
   overwrite what the device recorded.
9. Off day can be set on any activity; "keep label" is stored per label, so changing the label reopens the check.
10. Profile values the app holds: sex, date of birth, weight, max HR, FTP, body composition from weigh-ins.

### C.10 Suggestions (`suggestions.py`)

1. FTP raise: only rides on or after the current FTP's start date; best 20 min × 95% at least 3% above FTP.
2. Max HR raise: any sport (not only rides), chest strap only, highest 5 s average above current max; no date
   cut-off.
3. No suggestion at or below an earlier open, accepted or dismissed one of the same kind.
4. An accepted raise applies from the day it is accepted, not the ride's day.

### C.11 Trends, markers and breaks (`trends.py`, `progress.py`, `intensity.py`, `tag_check.py`, `vo2max.py`)

1. Watts at set HR: median power of HR-minute blocks within ±4 bpm of set HR over 4 weeks; needs 5 blocks. With
   fewer, a least-squares line through the blocks if there are 10 or more, HR variance 9 or more and a positive
   slope. Suggested set HR = median HR of HR-minute blocks once there are 5 rides.
2. Direction arrows: ±2% against 28 days before. Power curve windows 30, 90 and 365 days. eFTP and VO2 max fall back
   to the last value marked stale when the window is empty.
3. Fitness line: current EF = median of the last 6 Endurance rides (no date cap). Baseline = first 6 weeks of
   Endurance rides from the first ride or the end of the last break of kind training_break (only that kind resets
   it), active only once the 6 weeks are complete, needing 5 rides. The watts part restarts when set HR changes. If
   one part is missing the line uses the other. Colour: green/red only when the line moved more than 3.0 points
   against 7 days before and each of the last 2 Endurance rides is on that side; otherwise grey.
4. Recovery markers (HRV, resting HR): 7-day average (5 readings or more) against the 20th-80th percentile of the
   28 days before that week (days −34 to −7, 20 readings or more); on when outside on 3 days running. Sleep: same,
   5 nights and 20.
5. Weight marker: each day's last weigh-in; 7-day average (3 or more) against 20th-80th percentile of the 28 days
   before (8 or more); usual = median of those; on when outside on the same side 3 days running and at least 1% of
   usual away.
6. Training breaks: 14 days or more with no activity (recorded when the next one arrives), or a run of days with
   7-day load under half usual, start moved back 6 days. Breaks that overlap or touch (start ≤ previous end + 1 day)
   merge. Kinds: easy week, training break, other.
7. Intensity mix and tag check need an FTP for the day. Tag check reads the first cycling session, each share over
   that metric's own total zone time; an open failed check holds back coaching for that ride until answered.
8. VO2 max: each ride's W/kg uses that ride's own weight; the estimate is the highest of days −41 to 0; none when
   empty.

### C.12 Data profile (`data_profile.py`)

1. Recovery norms: last 60 days, 20th-80th percentile and median, no minimum count.
2. Coverage: a duration of 2 h or more counts as real when the ride is at least that long; sprints don't count for
   60 s and up; each record reports its best real effort.
3. Typical rides: medians; label = athlete's tag, else suggested, else "untagged".
4. Aerobic trend: medians with counts, indoor and outdoor together, with watts at set HR, 6-week drift and latest
   durability (10 kJ/kg).
5. Capacity: last 6 tests. Load: 6 Monday-Sunday weeks with activity counts, 7-day load and usual.
6. Technique: all time; a ride qualifies with L/R balance or platform centre offset; median, low, high and ride
   count for left/right PCO and standing %.
7. `as_of(day)`: a profile as it stood on a day, so later rides never leak into an earlier note.

### C.13 Flags (`flags.py`, migrations 0011 and 0017)

1. Rules and levels: recovery, fitness, sleep and weight show at every input level; FTP retest, FTP raise, max HR
   raise, load level and intensity mix only at questions or suggestions. Exempt from the one-a-week limit:
   recovery, FTP raise, max HR raise.
2. Recovery: the 3-day recovery marker plus a second sign. RPE sign: against the last 5 earlier rides with the same
   label and IF within ±0.05 (3 needed), RPE at median + 2 or more.
3. FTP retest: 2 of 3 signs. Watts at set HR: every day of the last 21 at the same set HR at or below 97% of the
   mean of the 42 days before (14 or more). RPE: 3 or more rides each with 2 or more earlier comparable rides (IF
   ±0.05), median difference 1 or more. Steps: power steps from 90% of FTP (Z4 floor) under 70% in range on 2
   workouts.
4. Load level: highest 7-day load in the 21 days before each break marked training break (including ones the app
   found and the athlete answered), averaged; due at 90%.
5. Fitness: green line = up (once per green spell); red on every one of 21 days = down.
6. Repeats per rule and direction. After "noted": fitness ±3.0 points (up: once per green spell); load level
   +10 points; FTP retest −3.0 points of watts at set HR, or 21 days without that sign; intensity mix 28 days;
   recovery, sleep, weight: the marker must go off on at least one day and come back. "Not relevant": 42 days.
7. Flag wording: headline 120 characters at most; every figure key must exist in the package.

### C.14 Coach package (`coach_package.py`, `coach_messages.py`)

1. Comparable activities: the 5 most recent of the same sport (rides also the same indoor/outdoor and label), off
   days and open tag checks left out; no length filter. Separately
   "last comparable": the single most recent of the same sport at least 90% as long (any label, indoor or out).
2. History: the 3 longest activities of the sport, the 3 biggest Monday-Sunday TRIMP weeks of the sport, cycling
   fitness peak.
3. Conversation: this activity's questions and answers plus the last 5 activities' threads (any sport), messages
   from break questions left out, each message at most 2,000 characters.
4. Memory: last 5 notes of the same sport, as date, headline and section titles.
5. Profile figures trimmed to 8 durations; counts written in words.
6. Day: 4- and 6-week bands, set HR, watts at set HR, EF, fitness line, recovery signal, conditions table.
7. Session fields: elapsed time, descent, average speed, average and max power, L/R balance, standing %, average
   and max HR, average and max temperature, effort breakdown line, per-lap and per-step figures, allowed tables,
   walking/hiking pace, cadence and steps, running power and grade-adjusted pace, off day, where RPE and feel came
   from, and what a short note leaves out.
8. Full notes: rides, runs, hikes, and walks of 6 km or 90 minutes; others short.

### C.15 Coach replies (`coach_notes.py`)

1. Reply checked before saving; any failure refuses the whole reply: at most 8 questions; sections at most
   brief 1, standard 2, full 3; groups load, aerobic, pacing, efforts, technique, pattern; tables efforts, laps,
   workout steps (only those allowed); every figure key and table key must exist in the package; any profile
   proposal must pass that section's check.
2. A note goes stale when the label, notes, RPE, feel, off day, processing version or prompt version changes.
   v1 rewrote it without a new question round. v2: the activity shows the note is out of date and Get coaching
   writes a new one, keeping the old.

### C.16 Coach settings and profile (`profile.py`, `profile_models.py`, `onboarding.py`)

1. Input level: reviews only (default): reviews and flags key changes, never suggests what to ride; questions: also
   asks questions that help the athlete decide; suggestions: also suggests sessions and targets.
2. Detail: brief (headline and main finding; 1 section); standard (default; headline, one line per group, what it
   adds up to; 2); full (also each metric against similar rides and records; 3).
3. Encouragement (praise only, not tone): measured (default; only records and clear improvements, saying what it
   rests on); moderate (also steady consistent work); plenty (good sessions often). Language: English.
4. Profile sections (12): sport background (past sport only), current riding and typical week, training days (with
   long day), indoor setup (ERG), bikes (which has the power meter, fit numbers), biomechanics, injuries and
   niggles, training preferences, other activities, goals (type and measure), notes, coach settings. The profile
   never stores a figure the app manages; goals say "watts at the middle of Z2" and the number is filled in from
   current values.
5. Note style for text sections; personal information that isn't about training goes to notes in the athlete's
   words, is acknowledged once and never built on.
6. Onboarding close: suggest a solid (not all-out) 5-minute effort and, another day, a solid 20-minute effort,
   tagged as tests; skip for riders without power; once, ask them to copy max HR and FTP into Garmin with zones as
   % of max HR and % of FTP.

### C.17 Workouts (`workouts.py`, `workout_fit.py`, `connect_delivery.py`) (release 2.3)

1. Targets stored as % only: 30-300% of FTP, 50-100% of max HR; converted half-up to watts or bpm when sent; Garmin
   zone numbers are never sent.
2. Without ERG, timed active steps with a power or HR target must be 3 min or more.
3. Power Z7 has no top: sent with a 2,000 W ceiling.
4. Step type "other" is written as active in the FIT file, so it is scored.

### C.18 Display only (never sent to the coach in v1; for JP to decide)

Gear combinations and ratios, gear changes, battery-low marks (under 50% or low/critical), Rally power phase and
peak power phase angles, running-dynamics colour bands (cadence 150/162/173/185, vertical ratio 6.0/7.4/8.6/10.1,
GCT balance 50.5/51.5), strength volume (reps × kg, bodyweight sets left out) and rest per set, seated time, live %
of W′ used on the chart, ~25 extra health readings (sleep stages, overnight HR, SpO2, respiration, steps, floors,
daily max HR) on the health pages. Overnight HR, breathing rate and steps now go to the coach (Part B 16); sleep stages, SpO2 and floors stay stored only.

### C.19 Coach text rules from `prompts/coach_notes_v11.md` and `coach_flags_v2.md`

All carried into the Coaching methods tab. Each one is listed there under the same words.

## Part D. Every named constant


Read straight from the code at v1.1.1 (commit 1237691), with v1's own comment where it has one. D3 carries each value over unless Part B lists a deliberate change. Long values are cut at 140 characters; the code holds the full value.

### `timeline.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 18 | `TIMER_EVENT` | `0` |  |
| 19 | `TIMER_ON` | `{0}` | start |
| 20 | `TIMER_OFF` | `{1, 4, 8, 9}` | stop, stop_all, stop_disable, stop_disable_all |
| 21 | `MIN_COVERAGE` | `0.5` |  |
| 26 | `FIELDS` | `{ "power": "power_w", "hr": "heart_rate_bpm", "cadence": "cadence_rpm", "speed": "enhanced_speed_mps", "altitude": "enhanced_altitude_m",...` |  |
| 36 | `CHART_FIELDS` | `{ **FIELDS, "lat": "position_lat_semicircles", "long": "position_long_semicircles", # Running and walking cadence's fractional part, and ...` |  |
| 165 | `STOP_MIN_S` | `180` | timer pauses or standing still of at least 3 minutes |
| 166 | `STILL_KPH` | `1.0` | slower than this counts as standing still |
| 167 | `JOIN_GAP_S` | `60` | stops with less than 60 s moving between them join into one |

### `processing.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 47 | `PROCESSING_VERSION` | `3` |  |
| 49 | `CYCLING` | `2` | Garmin's sport code |
| 50 | `INDOOR_SUB_SPORTS` | `("indoor_cycling", "virtual_activity")` | Garmin's activity types (names) at sync |
| 51 | `INDOOR_SUB_SPORT_CODES` | `(6, 58)` | indoor_cycling, virtual_activity in the file |
| 52 | `HR_DEVICES` | `{(1, 120), (0, 120), (3, 1), (2, 1)}` | (source_type, device_type): ANT/ANT+ heart_rate, BLE heart_rate |
| 53 | `SMART_TRAINERS` | `{(1, 17), (0, 17), (3, 7), (2, 7)}` | ANT+ fitness_equipment, BLE bike_trainer |

### `metrics.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 29 | `BEST_EFFORT_SECONDS` | `[1, 2, 5, 10, 15, 20, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 14400, 18000, 21600]` |  |
| 30 | `DURABILITY_KJ_PER_KG` | `[10, 20, 30, 40]` |  |
| 31 | `DURABILITY_SECONDS` | `[300, 1200]` |  |
| 32 | `NP_WINDOW_S` | `30` |  |
| 111 | `LAST_HOUR_MIN_S` | `3 * 3600` |  |
| 112 | `LAST_HOUR_BAND_BPM` | `4` | as watts at set HR (progress.WHR_BAND_BPM) |

### `zones.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 19 | `HR_PERCENTS` | `(50, 60, 70, 80, 90)` | % of max HR: Z1 to Z5 floors (Garmin's default model) |
| 20 | `POWER_PERCENTS` | `(55, 75, 90, 105, 120, 150)` | % of FTP: Z2 to Z7 starts (Garmin's default model) |
| 21 | `HR_ZONES` | `5` |  |
| 22 | `HR_NAMES` | `("Warm Up", "Easy", "Aerobic", "Threshold", "Maximum")` | Garmin's heart rate zone names, Z1 to Z5 |
| 23 | `POWER_NAMES` | `("Active Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max", "Anaerobic", "Neuromuscular")` |  |
| 24 | `POWER_ZONES` | `7` |  |
| 26 | `COASTING` | `0` | power position for 0 W |

### `load.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `WEIGHTING` | `{"male": (0.64, 1.92), "female": (0.86, 1.67)}` | Banister's k = a x e^(b HRr) |

### `ride_parts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 29 | `BLOCK_MIN_S` | `180` |  |
| 30 | `EFFORT_MIN_S` | `60` |  |
| 31 | `SPRINT_MIN_S` | `5` |  |
| 32 | `SPRINT_MAX_S` | `30` |  |
| 33 | `SPRINT_GAP_S` | `5` |  |
| 34 | `SPRINT_PCT_FTP` | `2.0` |  |
| 35 | `LONG_BLOCK_S` | `600` | one effort this long counts as structure |
| 38 | `KINDS` | `("tempo", "sweet_spot", "threshold", "vo2max", "anaerobic")` |  |
| 39 | `KIND_NAMES` | `{ "tempo": "tempo", "sweet_spot": "sweet spot", "threshold": "threshold", "vo2max": "VO2 max", "anaerobic": "anaerobic", "sprint": "sprin...` |  |
| 48 | `BASE_KEYS` | `{"Easy": "easy", "Steady Z2": "steady_z2", "Tempo": "tempo", "Mixed": "mixed"}` |  |
| 49 | `BASE_NAMES` | `{key: name for name, key in BASE_KEYS.items()}` |  |
| 52 | `SUGGEST_MIN_S` | `{"anaerobic": 60, "vo2max": 180, "threshold": 300, "sweet_spot": 600, "tempo": 600}` |  |

### `steady_blocks.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `ROLLING_S` | `30` |  |
| 22 | `LEAVE_S` | `30` | a stretch ends after more than this long out of its band |
| 23 | `MEASURED_FROM_S` | `120` |  |
| 24 | `HR_COVERAGE` | `0.9` |  |
| 25 | `QUALITY_BAND` | `(76, 105)` | % of FTP |
| 26 | `SWEET_SPOT` | `(88, 94)` | % of FTP |
| 27 | `THRESHOLD_FROM_PCT` | `95` |  |
| 28 | `MIN_S` | `{"z2": 600, "tempo": 180, "sweet_spot": 180, "threshold": 300}` |  |

### `sections.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `STEP_M` | `10` |  |
| 31 | `HYSTERESIS_M` | `3.0` |  |
| 32 | `MIN_GRADE_PCT` | `3.0` |  |
| 33 | `MAX_GRADE_PCT` | `37.45` |  |
| 34 | `CLIMB_MIN_GAIN_M` | `20.0` |  |
| 35 | `RISE_MIN_GAIN_M` | `10.0` |  |
| 36 | `STILL_KPH` | `1.0` | as activity_page.STILL_KPH |
| 37 | `HOURS_FROM_S` | `3 * 3600` | power and heart rate by hour from 3 hours, by third below |
| 38 | `ENDS_S` | `10` | heart rate at a section's start and end: the mean of its first and last 10 seconds |
| 39 | `PEAK_S` | `5` |  |
| 40 | `UPHILL` | `("climb", "rise")` |  |

### `coach_timeline.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 15 | `FIELDS` | `{**timeline.FIELDS, "temp": "temperature_c", "fractional_cadence": "fractional_cadence_rpm"}` |  |
| 16 | `PACE_SPORTS` | `("running", "hiking", "walking")` |  |
| 18 | `KIND_NAMES` | `{ "climb": "Climb", "rise": "Short rise", "descent": "Descent", "drop": "Short drop", "flat": "Flat", "stop": "Stop", "lap": "Lap", "step...` |  |
| 31 | `LEVEL_NAMES` | `{"z2": "Garmin Z2", "tempo": "tempo", "sweet_spot": "sweet spot", "threshold": "threshold"}` |  |

### `execution.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 24 | `COUNTED_INTENSITY` | `{0, 5}` | active, interval (Garmin's intensity type) |
| 25 | `POWER_TARGETS` | `{4, 7, 8, 9, 10}` | power, power_3s, power_10s, power_30s, power_lap (wkt_step_target) |
| 26 | `HR_TARGETS` | `{1, 13}` | heart_rate, heart_rate_lap |
| 27 | `TIMED` | `0` | wkt_step_duration time |
| 28 | `REPEAT_TYPES` | `set(range(6, 14)) \| {17, 18, 27}` | every repeat_until_* duration type |
| 29 | `POWER_SMOOTH_S` | `3` |  |
| 30 | `POWER_OFFSET` | `1000` | Garmin's workout_power: watts are stored plus 1000 |
| 31 | `HR_OFFSET` | `100` | Garmin's workout_hr: bpm are stored plus 100 |
| 59 | `SCORE_BANDS` | `((67, "Good"), (34, "Average"), (0, "Low"))` |  |

### `data_profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 34 | `RECORD_SECONDS` | `metrics.BEST_EFFORT_SECONDS` | one list of durations (ACT-RIDE-009, G12) |
| 35 | `WINDOWS` | `{"all": None, "90d": 90, "6w": 42}` |  |
| 36 | `TYPICAL_DAYS` | `42` |  |
| 37 | `NORM_DAYS` | `60` |  |
| 38 | `LOAD_WEEKS` | `6` |  |
| 39 | `TECHNIQUE_READY_RIDES` | `5` |  |

### `progress.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 28 | `EFTP_WINDOW_DAYS` | `42` |  |
| 29 | `EFTP_FACTOR` | `0.95` |  |
| 30 | `WHR_WINDOW_DAYS` | `28` |  |
| 31 | `WHR_BAND_BPM` | `4` |  |
| 32 | `WHR_MIN_BLOCKS` | `5` |  |
| 33 | `SUGGEST_AFTER_RIDES` | `5` |  |
| 34 | `TREND_LOOKBACK_DAYS` | `28` |  |
| 35 | `CURVE_WINDOWS` | `(30, 90, 365)` |  |
| 50 | `AEROBIC_TAG` | `"endurance"` |  |
| 250 | `DURABILITY_STEP` | `"10"` | kJ/kg: the first step, which most long rides reach |

### `trends.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 48 | `LOAD_DAYS` | `7` |  |
| 49 | `USUAL_WEEKS` | `6` |  |
| 50 | `BAND_WINDOWS` | `(7, 28, 42)` |  |
| 51 | `EF_RIDES` | `6` |  |
| 52 | `BASELINE_DAYS` | `42` |  |
| 53 | `BASELINE_MIN_RIDES` | `5` |  |
| 54 | `COLOUR_PCT` | `3.0` |  |
| 55 | `COLOUR_LOOKBACK_DAYS` | `7` |  |
| 56 | `RECOVERY_DAYS` | `28` | the athlete's own range: the 4 weeks before the week |
| 57 | `RECOVERY_WEEK_DAYS` | `7` |  |
| 58 | `RECOVERY_MIN_WEEK` | `5` | readings needed for the 7-day average |
| 59 | `RECOVERY_MIN_RANGE` | `20` | readings needed for the 4-week range |
| 60 | `RECOVERY_RUN` | `3` | days running outside the range |
| 61 | `SLEEP_MIN_WEEK` | `5` |  |
| 62 | `SLEEP_MIN_RANGE` | `20` |  |
| 63 | `WEIGHT_MIN_WEEK` | `3` | D0128 |
| 64 | `WEIGHT_MIN_RANGE` | `8` |  |
| 65 | `WEIGHT_MIN_CHANGE` | `0.01` | the 7-day average at least 1% of the usual away from it (scale noise; design note 3) |
| 66 | `GAP_DAYS` | `14` |  |
| 67 | `LOW_WEEK_SHARE` | `0.5` |  |
| 68 | `BREAK_KINDS` | `("easy_week", "training_break", "other")` |  |

### `intensity.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 14 | `BANDS` | `( ("above", "Above threshold", "z5"), ("high", "High aerobic", "z4"), ("low", "Low aerobic", "z2"), )` |  |
| 20 | `MIXES` | `("pyramidal", "polarised", "threshold")` |  |
| 23 | `RANGES` | `{ "pyramidal": {"low": (65, 85), "high": (12, 28), "above": (3, 10)}, "polarised": {"low": (72, 85), "high": (0, 10), "above": (10, 20)},...` |  |
| 31 | `SHIFT_POINTS` | `1.5` |  |

### `tag_check.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `CHECK_FROM` | `date(2026, 12, 3)` | D0155: rides from this day on; older rides aren't checked |
| 22 | `CHECKED_TAGS` | `("easy", "endurance")` |  |
| 23 | `MIN_SECONDS` | `20 * 60` | of both heart rate and power |
| 24 | `GAP` | `0.35` | heart rate's share in Z3 and up over power's |
| 38 | `SELECT` | `"""SELECT a.id, a.local_date, l.tag, COALESCE(l.off_day, 0) AS off_day, l.tag_kept, v.hr_s, v.hr_z3_up_share, v.power_s, v.power_z3_up_sh...` |  |

### `suggestions.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `FTP_MARGIN` | `1.03` |  |

### `flags.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 51 | `LOAD_HIGH_RATIO` | `1.5` | "a week well above usual": 7-day load at 1.5 times usual load or more |
| 52 | `LOAD_LOW_RATIO` | `0.5` | under half usual (the low-week rule in app/trends.py) |
| 53 | `RECENT_DAYS` | `3` |  |
| 54 | `POOR_FEEL` | `25` | Weak (25) or Very weak (0) |
| 55 | `RPE_HIGH` | `2` |  |
| 56 | `RPE_COMPARE_RIDES` | `5` |  |
| 57 | `RPE_MIN_COMPARE` | `3` |  |
| 58 | `IF_MATCH` | `0.05` |  |
| 60 | `SIGN_DAYS` | `21` |  |
| 61 | `SIGN_BEFORE_DAYS` | `42` |  |
| 62 | `SIGN_BEFORE_MIN_DAYS` | `14` |  |
| 63 | `WHR_DROP_PCT` | `3.0` |  |
| 64 | `RPE_UP` | `1` |  |
| 65 | `RPE_UP_MIN_RIDES` | `3` |  |
| 66 | `RPE_UP_MIN_COMPARE` | `2` |  |
| 67 | `THRESHOLD_STEP_SHARE` | `zones.POWER_PERCENTS[2] / 100` | Z4 starts at 90% of FTP (app/zones.py) |
| 68 | `STEP_FAIL_PCT` | `70` |  |
| 69 | `STEP_FAIL_WORKOUTS` | `2` |  |
| 70 | `SIGNS_NEEDED` | `2` |  |
| 72 | `LOAD_LEVEL_BREAKS` | `2` |  |
| 73 | `LOAD_LEVEL_DAYS` | `21` |  |
| 74 | `LOAD_LEVEL_SHARE` | `0.9` |  |
| 75 | `LOAD_STEP_PCT` | `10.0` |  |
| 77 | `MIX_DAYS` | `28` |  |
| 78 | `MIX_MIN_ACTIVITIES` | `8` |  |
| 80 | `FITNESS_DOWN_DAYS` | `21` |  |
| 81 | `FITNESS_STEP_PCT` | `3.0` |  |
| 83 | `WEEK_DAYS` | `7` |  |
| 84 | `QUIET_DAYS` | `42` |  |
| 86 | `PROMPT_VERSION` | `2` |  |
| 87 | `PROMPT_PATH` | `Path(__file__).parent / "prompts" / f"coach_flags_v{PROMPT_VERSION}.md"` |  |
| 88 | `REPLY_TOKENS` | `1500` |  |
| 89 | `DEFAULT_LEVEL` | `"reviews only"` |  |
| 90 | `SUGGESTION_RULES` | `{"ftp": "ftp_raise", "max_hr": "max_hr_raise"}` |  |
| 577 | `SCHEMA` | `FlagWording.model_json_schema()` |  |

### `vo2max.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `INTERCEPT` | `16.6` |  |
| 18 | `SLOPE` | `8.87` | ml/kg/min per W/kg |
| 19 | `WINDOW_DAYS` | `42` |  |
| 20 | `DURATION_S` | `"300"` |  |
| 21 | `METHOD` | `"Sitko et al. 2021"` |  |

### `ftp.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 18 | `TEST_FACTOR` | `0.95` |  |

### `athlete_profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `KINDS` | `("birth_date", "sex", "weight_kg", "max_hr")` |  |
| 24 | `SEXES` | `("female", "male")` | for TRIMP's weighting only (decision 0109) |
| 25 | `SOURCES` | `("settings", "onboarding", "weigh_in", "ride", "suggestion")` |  |
| 26 | `SOURCE_NAMES` | `{"weigh_in": "weigh-in"}` |  |
| 27 | `FIGURE_KINDS` | `{"max_hr": "max_hr_bpm", "weight_kg": "weight_kg"}` |  |

### `activity_log.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `TAG_GROUPS` | `[ ( "Training", [ ("easy", "Easy", "Recovery spin, Z1"), ("endurance", "Endurance", "Steady aerobic riding, Z2"), ("tempo", "Tempo", "Z3 ...` |  |
| 51 | `TAGS` | `[key for _, tags in TAG_GROUPS for key, _, _ in tags]` |  |
| 52 | `TAG_NAMES` | `{key: name for _, tags in TAG_GROUPS for key, name, _ in tags}` |  |
| 53 | `TAG_LINES` | `{key: line for _, tags in TAG_GROUPS for key, _, line in tags}` |  |
| 54 | `TEST_TAGS` | `{"test_5min": "5min", "test_20min": "20min"}` |  |
| 55 | `TEST_SECONDS` | `{"5min": 300, "20min": 1200}` |  |
| 56 | `FEEL_CHOICES` | `[(0, "Very weak"), (25, "Weak"), (50, "Normal"), (75, "Strong"), (100, "Very strong")]` |  |
| 88 | `CHECK_ANSWERS` | `("off_day", "keep")` | the third answer, Change tag, is the log form (FIG-017) |
| 122 | `TEST_COLUMNS` | `"id, athlete_id, activity_id, test_date AS day, kind, power_w AS watts, lap_power_w AS lap_watts"` |  |

### `activity_store.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 19 | `SESSION_MESG` | `18` | Garmin's mesg_num for session (time_in_zone.reference_mesg) |
| 20 | `GEAR_EVENTS` | `("front_gear_change", "rear_gear_change")` |  |
| 21 | `STEADY_VI` | `1.1` | drift is a fair figure on a ride this steady |
| 254 | `GARMIN_PRODUCT_NAMES` | `{ "edge_1050": "Edge 1050", "epix_gen2_pro_47": "epix Pro (Gen 2) 47 mm", "epix_gen2_pro_51": "epix Pro (Gen 2) 51 mm", "hrm_pro_plus": "...` |  |
| 263 | `MAKER_NAMES` | `{"sram": "SRAM", "shimano": "Shimano", "favero": "Favero", "wahoo_fitness": "Wahoo"}` |  |
| 462 | `ACTIVITY_SELECT` | `"""SELECT a.id, a.athlete_id, a.garmin_id, a.start_utc, a.start_local, a.local_date, a.sport, a.sub_sport, a.indoor, a.name, a.course_nam...` |  |

### `coach_package.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 38 | `FULL_SPORTS` | `("cycling", "running", "hiking")` |  |
| 39 | `LONG_WALK_M` | `6000` |  |
| 40 | `LONG_WALK_S` | `5400` |  |
| 41 | `MAX_SECTIONS` | `{"brief": 1, "standard": 2, "full": 3}` |  |
| 42 | `DEFAULT_DETAIL` | `"standard"` |  |
| 43 | `RECENT_ACTIVITIES` | `5` |  |
| 44 | `SAME_WORKOUT_LIMIT` | `3` |  |
| 45 | `RECENT_NOTES` | `5` |  |
| 46 | `HISTORY_TOP` | `3` |  |
| 47 | `COMPARABLE_SHARE` | `0.9` | "last comparable": last activity of the sport at least 90% as long |
| 48 | `RECORD_NAMES` | `{"all": "all time", "90d": "last 90 days", "6w": "last 6 weeks"}` |  |
| 50 | `KEY_RECORD_SECONDS` | `(5, 60, 300, 1200, 3600, 7200, 14400, 21600)` |  |
| 51 | `HR_BANDS` | `("Warm Up", "Easy", "Aerobic", "Threshold", "Maximum")` |  |
| 52 | `POWER_BANDS` | `zones.POWER_NAMES` |  |
| 53 | `PACE_SPORTS` | `("running", "walking", "hiking")` |  |
| 56 | `CONDITION_READINGS` | `( ("rhr", "Resting HR", "resting_hr_bpm", "bpm"), ("hrv", "HRV overnight", "hrv_ms", "ms"), ("sleep_hours", "Sleep", "sleep_s", "h"), )` |  |

### `coach_notes.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 54 | `PROMPT_VERSION` | `11` |  |
| 55 | `PROMPT_PATH` | `Path(__file__).parent / "prompts" / f"coach_notes_v{PROMPT_VERSION}.md"` |  |
| 56 | `LOOKING_AHEAD_LEVELS` | `("questions", "suggestions")` |  |
| 57 | `GROUPS` | `("load", "aerobic", "pacing", "efforts", "technique", "pattern")` |  |
| 58 | `TABLES` | `("efforts", "laps", "workout_steps")` |  |
| 59 | `REPLY_TOKENS` | `3000` | the note itself; coach_api adds room for thinking |
| 60 | `MAX_QUESTIONS` | `8` | sanity cap on broken replies only, never a target |
| 130 | `SCHEMA` | `CoachNote.model_json_schema()` |  |
| 131 | `CHECK_SCHEMA` | `CoachCheck.model_json_schema()` |  |
| 210 | `LATE_KEYS` | `("stage", "conversation")` |  |

### `coach_messages.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `MAX_LENGTH` | `2000` |  |
| 17 | `RECENT_THREADS` | `5` |  |

### `profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `SECTIONS` | `{ "background": "Sport background", "current_training": "Current riding and typical week", "availability": "Training days", "indoor_setup...` |  |
| 37 | `DATA_SECTIONS` | `( "current_training", "availability", "indoor_setup", "kit", "injuries", "training_preferences", "other_activities", "goals", "coach_sett...` |  |
| 48 | `TEXT_SECTIONS` | `tuple(s for s in SECTIONS if s not in DATA_SECTIONS)` |  |
| 51 | `COMPANY` | `("solo", "group", "mixed")` |  |
| 52 | `STYLES` | `("structured", "unstructured", "mixed")` |  |
| 53 | `MIXES` | `intensity.MIXES` |  |
| 54 | `INJURY_STATUS` | `("current", "past")` |  |
| 55 | `SOURCES` | `("onboarding", "chat", "settings", "coach")` |  |
| 58 | `NOTE_STYLE` | `'Write text sections as short note-style lines, one point per line starting with "- ", like ' '"- Mainly solo" or "- Left knee niggle on ...` |  |
| 64 | `DAYS` | `("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")` |  |
| 65 | `GOAL_TYPES` | `("metric", "event", "general")` |  |
| 67 | `MEASURES` | `{ "watts_at_z2": "Watts at the middle of Z2", "ftp": "FTP", "best_5min": "Best 5-minute power", "best_20min": "Best 20-minute power", "we...` |  |
| 77 | `COACH_SETTINGS` | `{ "input_level": ["reviews only", "questions", "suggestions"], "detail": ["brief", "standard", "full"], "encouragement": ["measured", "mo...` |  |
| 201 | `WEEKDAYS` | `{day: n for n, day in enumerate(DAYS, start=1)}` |  |

### `profile_models.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `SCHEMA_VERSION` | `1` |  |
| 19 | `DAYS` | `Day.__args__` |  |
| 20 | `MEASURES` | `("watts_at_z2", "ftp", "best_5min", "best_20min", "weight", "other")` |  |
| 154 | `DOCUMENTS` | `{ "background": Text, "current_training": CurrentTraining, "indoor_setup": IndoorSetup, "kit": Kit, "injuries": Injuries, "training_prefe...` |  |
| 167 | `TABLES` | `{"availability": Availability, "goals": Goals}` |  |

### `onboarding.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 25 | `KICKOFF` | `"Start onboarding."` |  |
| 26 | `REPLY_TOKENS` | `1500` | the reply itself; coach_api adds room for thinking |
| 27 | `HISTORY_DAYS` | `90` |  |
| 34 | `API_ROLES` | `{"athlete": "user", "coach": "assistant"}` |  |
| 35 | `STORED_ROLES` | `{api: stored for stored, api in API_ROLES.items()}` |  |
| 171 | `SECTION_LIST` | `'Text sections ("content" is short note-style lines):\n' + "\n".join(f"- {key}: {profile.SECTIONS[key]}" for key in profile.TEXT_SECTIONS...` |  |
| 187 | `SYSTEM` | `"""You are the coach in CycloTron, a private, self-hosted coaching app for serious athletes who record their training with Garmin. This c...` |  |
| 303 | `FIELDS` | `{ "birth_date": ("figure", "birth_date", None), "weight_kg": ("figure", "weight_kg", None), "max_hr": ("figure", "max_hr", None), "input_...` |  |
| 316 | `WEIGHT_KG` | `(30.0, 200.0)` |  |
| 317 | `MAX_HR_BPM` | `(120, 230)` |  |
| 318 | `FTP_W` | `(30, 600)` |  |
| 320 | `NUMBER_INPUTS` | `{ "weight_kg": ("Weight in kg", WEIGHT_KG[0], WEIGHT_KG[1], "0.1"), "max_hr": ("Max heart rate in bpm", MAX_HR_BPM[0], MAX_HR_BPM[1], "1"...` |  |
| 391 | `SCHEMA` | `Reply.model_json_schema()` |  |

### `workouts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `STEP_TYPES` | `{ # stored value: Connect's name "warmup": "Warm up", "active": "Bike", "recover": "Recover", "rest": "Rest", "cooldown": "Cool down", "o...` |  |
| 38 | `DURATION_KINDS` | `{ "time": "Time", "distance": "Distance", "lap_press": "Lap Button Press", "calories": "Calories", "hr_below": "Heart Rate Below", "hr_ab...` |  |
| 48 | `TARGET_KINDS` | `{ "open": "No Target", "speed": "Speed", "cadence": "Bike Cadence", "hr_zone": "Heart Rate Zone", "hr_pct_max": "Custom Heart Rate", "pow...` |  |
| 57 | `FAMILY` | `{ # a secondary target can't be of the primary's family (Connect's builder) "power_zone": "power", "power_pct_ftp": "power", "hr_zone": "...` |  |
| 65 | `POWER_ZONES` | `zones.POWER_ZONES` |  |
| 66 | `HR_ZONES` | `zones.HR_ZONES` |  |
| 67 | `POWER_PCT_RANGE` | `(30, 300)` | % of FTP (JP 29 Nov: 300, so ramp tests fit) |
| 68 | `HR_PCT_RANGE` | `(50, 100)` | % of max HR (JP 29 Nov) |
| 69 | `CADENCE_RANGE` | `(1, 255)` | rpm, the FIT field's range |
| 70 | `NON_ERG_MIN_S` | `180` | 3 minutes (JP 29 Nov) |
| 71 | `MAX_STEP_S` | `86399` |  |
| 72 | `MAX_STEP_M` | `42_949_672` | the FIT duration field (uint32 centimetres) |
| 73 | `MAX_STEP_KCAL` | `4_294_967_295` | the FIT duration field (uint32) |
| 74 | `REPEAT_COUNT_RANGE` | `(2, 99)` |  |
| 75 | `NAME_MAX` | `80` |  |
| 76 | `NOTES_MAX` | `512` |  |
| 77 | `NOTE_MAX` | `200` |  |
| 78 | `Z7_CEILING_W` | `2000` | power Z7 has no top; a target leaving CycloTron needs one (JP 29 Nov) |
| 80 | `TAG_GROUPS` | `[g for g in activity_log.TAG_GROUPS if g[0] in ("Training", "Tests")]` |  |
| 81 | `TAGS` | `{key for _, tags in TAG_GROUPS for key, _, _ in tags}` |  |
| 442 | `CHART_OPEN_S` | `300` | an untimed step is drawn as 5 minutes wide |
| 506 | `STEP_COLUMNS` | `( "step_no", "step_type", "duration_kind", "duration_s", "duration_m", "duration_kcal", "duration_pct", "repeat_from_step", "repeat_count...` |  |
| 519 | `TARGET_COLUMNS` | `( "step_no", "slot", "kind", "zone", "low_pct", "high_pct", "low_rpm", "high_rpm", "low_kmh", "high_kmh", )` |  |
| 698 | `NEWEST` | `"SELECT w.id, w.created_utc, v.id AS version_id, v.version_no, v.created_utc AS updated_utc " "FROM workouts w JOIN workout_versions v ON...` |  |

### `plan.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 336 | `SESSION_SELECT` | `"""SELECT p.id, p.local_date, p.workout_version_id, v.workout_id, v.name, v.notes, v.tag, m.activity_id, m.matched_by FROM planned_sessio...` |  |

### `cards.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `FOCUS_DAYS` | `28` | load line and intensity mix: 4 weeks |
| 18 | `SPORT_DAYS` | `7` |  |
| 20 | `RECENT` | `3` | Recent Activities on Home, as Connect |
| 23 | `SPORT_NOUNS` | `{ "cycling": ("Ride", "Rides"), "running": ("Run", "Runs"), "walking": ("Walk", "Walks"), "hiking": ("Hike", "Hikes"), "training": ("Sess...` |  |
| 31 | `SPORT_NAMES` | `{ "cycling": "Cycling", "running": "Running", "walking": "Walking", "hiking": "Hiking", "training": "Strength", "swimming": "Swimming", }` |  |

### `card_training.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `POWER_RECORDS` | `(1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 18000)` |  |

### `sport_display.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 300 | `CYCLING` | `Display( noun="ride", zones=("hr", "power"), header=_CYCLING_HEADER, charts=_CYCLING_CHARTS, stats=_CYCLING_STATS, lap_columns=_LAP_COLUM...` |  |
| 406 | `WALKING` | `Display( noun="walk", zones=("hr",), header=_WALKING_HEADER, charts=_WALKING_CHARTS, stats=_WALKING_STATS, lap_columns=_WALKING_LAPS, int...` |  |
| 440 | `BANDS` | `{ "run_cadence": Band(0, ((150, "Red"), (162, "Orange"), (173, "Green"), (185, "Blue"), (None, "Purple"))), "vertical_ratio": Band(1, ((6...` |  |
| 547 | `RUNNING` | `Display( noun="run", zones=("hr",), header=_RUNNING_HEADER, charts=_RUNNING_CHARTS, stats=_RUNNING_STATS, lap_columns=_RUNNING_LAPS, inte...` |  |
| 565 | `EXERCISE_WORDS` | `{"sit_up": "Sit-up", "push_up": "Push-up", "pull_up": "Pull-up", "warm_up": "Warm-up"}` |  |
| 566 | `NOT_IDENTIFIED` | `"Not identified"` | Connect's "Choose an Exercise": the watch couldn't tell which exercise it was |
| 594 | `BODYWEIGHT` | `frozenset((c, e) for c, e in _BODYWEIGHT_LIST["bodyweight"])` |  |
| 638 | `STRENGTH` | `Display( noun="session", zones=("hr",), header=_STRENGTH_HEADER, charts=(_HEART_RATE,), stats=_STRENGTH_STATS, lap_columns=(), interval_c...` |  |
| 651 | `HIKING` | `replace(WALKING, noun="hike")` |  |
| 674 | `OTHER` | `Display( noun="activity", zones=("hr",), header=_OTHER_HEADER, charts=(_ELEVATION, _HEART_RATE), stats=_OTHER_STATS, lap_columns=(), inte...` |  |
| 687 | `MAIN_STATS` | `( "Power", "Heart Rate", "Timing", "Speed", "Pace", "Workout Details", "Elevation", "Bike Cadence", "Cadence", )` |  |
| 700 | `CHIP_ORDER` | `("power", "hr", "altitude")` |  |
| 703 | `TAB_NAMES` | `{ "stats": "Stats", "sets": "Sets", "laps": "Laps", "intervals": "Intervals", "zones": "Zones", "curve": "Curve", "shifting": "Shifting",...` |  |
| 714 | `DISPLAYS` | `{"cycling": CYCLING, "running": RUNNING, "walking": WALKING, "hiking": HIKING}` |  |
| 717 | `SUB_SPORT_DISPLAYS` | `{("training", "strength_training"): STRENGTH}` |  |

### `web.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 31 | `HERE` | `Path(__file__).parent` |  |
| 66 | `ONBOARDING_GATED` | `{ "home.html", "activities.html", "activity.html", "calendar.html", "calendar_pop.html", "calendar_note.html", "coach_messages.html", "ca...` |  |

### `activity_page.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 42 | `SEMICIRCLE_DEG` | `180 / 2**31` |  |
| 48 | `STOP_MIN_S` | `timeline.STOP_MIN_S` |  |
| 49 | `STILL_KPH` | `timeline.STILL_KPH` |  |
| 50 | `JOIN_GAP_S` | `timeline.JOIN_GAP_S` |  |

### `activity_data.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 44 | `BATTERY_LOW` | `{"low", "critical"}` | FIT battery_status worse than ok |
| 45 | `BATTERY_LOW_PCT` | `50` |  |

### `garmin_figures.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 13 | `SUMMARY_KEYS` | `{ "training_load": "activityTrainingLoad", "moderate_intensity_min": "moderateIntensityMinutes", "vigorous_intensity_min": "vigorousInten...` |  |
| 25 | `WHOLE` | `("moderate_intensity_min", "vigorous_intensity_min", "body_battery_change")` |  |
| 26 | `KILOJOULES` | `("calories_consumed_kcal",)` |  |
| 27 | `TEXT` | `("training_effect_label",)` |  |
| 30 | `GARMIN_KJ_PER_KCAL` | `4.19` |  |

### `connect_delivery.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 34 | `PENDING_MAX` | `timedelta(minutes=30)` | a sign-in left waiting for its code longer than this is dropped |
| 35 | `CALENDAR_DAYS` | `14` | EXT-GCN-007: today and the next 14 days |
| 36 | `CYCLING` | `{"sportTypeId": 2, "sportTypeKey": "cycling"}` |  |
| 37 | `STEP_TYPE` | `{ # CycloTron's step type: Connect's stepType (c-wkt 2, 4) "warmup": (1, "warmup"), "cooldown": (2, "cooldown"), "active": (3, "interval"...` |  |
| 45 | `END` | `{ # duration kind: Connect's endCondition and endConditionCompare (c-wkt 10.1) "lap_press": (1, "lap.button", None), "time": (2, "time", ...` |  |
| 55 | `TARGET` | `{ # target kind: Connect's workoutTargetType (c-wkt 10.2) "open": (1, "no.target"), "power_zone": (2, "power.zone"), "power_pct_ftp": (2,...` |  |
| 64 | `SIGN_IN_ERRORS` | `{ GarminConnectAuthenticationError: "Garmin refused the email or password.", GarminConnectTooManyRequestsError: "Garmin refused too many ...` |  |

### `workout_fit.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 28 | `N` | `Profile["mesg_num"]` |  |
| 29 | `POWER_OFFSET` | `1000` | Garmin's workout_power: watts are stored plus 1000 |
| 30 | `HR_OFFSET` | `100` | Garmin's workout_hr: bpm are stored plus 100 |
| 31 | `INTENSITY` | `{ "warmup": "warmup", "active": "active", "recover": "recovery", "rest": "rest", "cooldown": "cooldown", "other": "active", # as Connect'...` |  |
| 39 | `DURATION_TYPE` | `{ "time": "time", "distance": "distance", "calories": "calories", "lap_press": "open", "hr_below": "hr_less_than", "hr_above": "hr_greate...` |  |

### `fit_reader.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `ACTIVITY_FILE` | `4` | file_id.type for an activity file (Garmin's file type list) |

### `sync.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 31 | `PAGE_SIZE` | `100` |  |
| 32 | `HISTORY_CHUNK_DAYS` | `30` |  |
| 35 | `DAY_KINDS` | `{ "hrv": lambda c, d: c.get_daily_hrv(d), "summary": lambda c, d: c.get_daily_summaries(d, d), "body_battery": lambda c, d: c.get_daily_b...` |  |
| 43 | `RANGE_KINDS` | `{ "sleep": lambda c, s, e: c.get_daily_sleep_summaries(s, e), "hrv": lambda c, s, e: c.get_daily_hrv_summaries(s, e), "summary": lambda c...` |  |
| 127 | `SLEEP_KEYS` | `("sleepTimeSeconds", "deepSleepSeconds", "sleepStartTimestampGMT", "sleepStartTimestampLocal")` |  |
| 152 | `TYPE_SPORTS` | `{ "indoor_cycling": ("cycling", "indoor_cycling"), "virtual_ride": ("cycling", "virtual_activity"), "road_biking": ("cycling", "road"), "...` |  |
| 275 | `WEIGH_IN_RANGE_DAYS` | `30` |  |

