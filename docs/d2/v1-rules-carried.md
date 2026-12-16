# v1 rules carried into v2 (D2 annex)

Dec 10, 2026. Read from v1 (JRyds/cyclotron) at v1.1.1, commit 1237691, file by file. Every rule here was checked
against the code line named, not taken from a review.

## Part A. How to read this

- D3 builds every rule in Part C and every constant in Part D exactly as v1 had it, unless Part B lists a
  deliberate change. Nothing is dropped by leaving it out of the methodology tab: the methodology tab says what each
  figure means and how the coach uses it; this file holds v1's exact working.
- Where the methodology tab and this file differ, Part B says which wins and why. If Part B is silent, this file
  wins and the methodology tab is wrong: report it.
- "Display only" marks a figure v1 showed on a screen but never sent to the coach. Those are listed in Part C.18. JP decided on 10 Dec to leave them out:
  v2 is not a copy of Garmin Connect, and they are of no use to a coach.
- **v1's code is the reference implementation.** Parts C and D say what each rule is; the exact edge cases (rounding,
  which side of a boundary a value falls, what happens with missing data, validation limits) are whatever v1's
  function does at commit 1237691. For every module that carries a v1 rule, D3 ports v1's own tests for that function
  (v1 has 673) as acceptance tests, and adds a test for each edge case in Part E. A v2 function that differs from v1
  on one of them fails CI unless Part B lists the change.
- Part E lists edge cases found in the second check (Gemini, 10 Dec), file and line, so none is lost.

## Part B. Deliberate changes from v1

Each is either decided by JP or a v2 addition on top of v1. None removes a v1 rule.

| # | Area | v1 | v2 | Why / who decided |
| --- | --- | --- | --- | --- |
| 1 | NP | Garmin's NP from the FIT session (`processing.py:197`) | App computes NP itself, from 30 s, pauses the intervals.icu way | JP, 10 Dec (v1 findings decision 1) |
| 2 | TRIMP resting HR | That day's Garmin resting HR, locked on first fill (`load.py:12-14, 61-95`) | Mean of the 7 days ending that day, at least 3 readings; locked once computed (old activities never move); no sex set means blank, as v1 | JP's Gemini audit found single-day RHR noisy; Buchheit 2014 |
| 3 | Best-effort durations | 18 (`metrics.py:29`); 15 on the FTP card (`card_training.py:30`) | One list everywhere: v1's 18 plus 3, 7 and 12 min (21) | 3/7/12 feed CP from rides; one list stops the card and the profile disagreeing |
| 4 | CP and W′ | 2-point from the 5 and 20-min test efforts (`ftp.py:103-110`, `web.py:113-121`) | v1's 2-point kept, plus the 3/7/12-min CP test and CP from rides (3/7/12 of 90 days) | Addition (JP: keep CP testing, it feeds durability) |
| 5 | Efforts | Hard efforts, tempo/sweet spot blocks, sprints (`ride_parts.py:117-160`) | v1's three detectors unchanged (`ride_parts.py:117-160`; they still label the ride), plus CP-model maximal/sustained efforts (GoldenCheetah) and matches (Allen) | Addition (JP: find efforts on any terrain) |
| 6 | EF and decoupling | Whole ride (`processing.py:202, 221`), shown with "not a steady ride" when VI > 1.1 | Whole ride kept as v1, plus EF and decoupling per Power Z2 steady block of 20 min or more | Addition: whole-ride figures are noisy on mixed rides |
| 7 | Conversation | One question round, then one note; no replies after it (`coach_notes.py:3-6, 249-299`) | Question round, note, then the athlete can reply and the coach answers | Product brief, approved by JP |
| 8 | Coach trigger | The coach read the activity the first time the athlete saved its log with a label (after any open tag check was answered), or when they pressed Get coach notes (`routes/pages.py:380-393`) | Only when the athlete presses Get coaching | JP, 10 Dec (brief) |
| 9 | Untagged rides | No note until the ride is tagged (`coach_notes.py:6`) | Get coaching asks for the label first, pre-filled with the suggested one | Same rule, fits the button |
| 10 | Spending | Console limits only | No app-side cap or billing | JP, 10 Dec |
| 11 | Body Battery, Sleep Score, stress | Stored and shown (`health.py`) | Not used or shown (Garmin estimates) | JP, 10 Dec |
| 12 | Estimated FTP | On Home (`progress.py`) | Kept on Home, labelled "from rides", next to the real FTP | JP, 10 Dec |
| 13 | Onboarding | Coach chat collects figures | Plain form for FTP, max HR, weight, birth date; coach chat for goals and context | JP, 10 Dec (v1 findings decision 4) |
| 14 | Home resting HR | 7-day average with no minimum (`cards.py:85-94`) | The same 7-day figure as TRIMP (3 readings or more), so Home and load never disagree | Removes a second, conflicting figure |
| 15 | Fitness/fatigue/form | Not in v1 (v1 had load against usual) | Added on TRIMP (42/7); v1's load against usual kept | Addition |
| 16 | Morning readings to the coach | That activity's morning only: resting HR, HRV, sleep hours against 60-day norms (`coach_package.py:56-60, 572-609`) | The last 14 mornings, and also overnight average HR, overnight breathing rate and steps, each against usual | JP, 10 Dec: health data should help explain HR running hot (sleep loss raises RPE, lowers endurance) |
| 17 | Coach wording | "Garmin Z2" for Z2 steady blocks (`coach_timeline.py:31`); never "fitness", "fatigue" or "form" for load (`coach_notes_v11.md:149, 151`) | "Power Z2" or "HR Z2", never "Garmin Z2"; fitness, fatigue and form name the new 42/7-day model only, and 7-day load stays "7-day load" | JP's Gemini audit of v1.0.5 flagged "Garmin Z2"; fitness/fatigue/form now name a figure v1 didn't have |
| 18 | Tag check start | Rides before 3 Dec 2026, when the check shipped, never checked (`tag_check.py:21`) | Every ride checked | The date was v1's launch date for the check, not a training rule |
| 19 | Coach package | Profile part: power records trimmed to 8 durations, EF this 6 weeks and the 6 before, 6-week drift (`coach_package.py:612-637`) | The whole data profile (records trimmed to the same 8 durations, coverage, typical rides, trends) | Addition: the coach judges whether a ride was normal for its type |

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
7. Edge/Epix session timestamp bug: whenever a session has a start time and elapsed time, its end is
   max(timestamp, start_time + ceil(total_elapsed_time)) (start + elapsed alone when there is no timestamp).
8. When no FIT file is available, sport comes from Garmin's `typeKey`, mapped to (sport, sub_sport, indoor).
9. Indoor = sub_sport indoor_cycling or virtual_activity. Chest strap = an ANT/BLE HR device in `HR_DEVICES`.
   Smart trainer = a device in `SMART_TRAINERS`. ERG = indoor and smart trainer and the athlete's ERG setting on and
   a workout followed. `trainer_mode` and `spin_up_s` are frozen the first time a ride is processed
   (`settings_used`), so later setting changes never move old rides.
10. Multisport files are processed per session. The coach note, timeline and package skip multi-session activities
    (`coach_package.supported`, `coach_timeline` returns none).
11. Cycling sessions without power (or all 0 W) still get `base` and `suggested_tag` from HR.

### C.2 Ride figures (`metrics.py`, `processing.py`, `activity_store.py`)

1. NP needs 30 s or more of timer time and at least one 30 s window with 15 s or more of power (the 50% rule). IF = NP ÷ FTP; TSS from timer time. No FTP: no IF, TSS, power zones or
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
   typed by the athlete in Garmin. Carried. Not used: Garmin's training load, Training Effect label, intensity
   minutes (moderate, vigorous), resting calories, Body Battery change and sweat loss, all Garmin's own estimates.
8. Rounding: every stored or shown figure is rounded half-up (2.5 to 3, −2.5 to −3) through `display.py`, never
   "−0.0"; Python's own round() is used only where Part E says so.

### C.3 Zones (`zones.py`)

1. Power: Z2 to Z7 start at 55, 75, 90, 105, 120 and 150% of FTP (Garmin's default 7-zone model); Z1 from 1 W;
   0 W or less is coasting; Z7 has no top; exactly 150% is Z7. Names: Active Recovery, Endurance, Tempo, Threshold,
   VO2 Max, Anaerobic, Neuromuscular.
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
   by the unrounded average % of FTP: over 120 anaerobic, over 105 VO2 max, otherwise threshold (so 105.5% is VO2
   max). The average is not checked against 95% again after merging.
2. Tempo and sweet spot blocks: forward 60 s power at 76% of FTP or more and under 95%, outside hard efforts, gaps
   under 30 s merged; a merged run is cut at the first second a hard effort holds; 3 min or more; dropped if its
   average is under 76%; sweet spot when the average is 88% or more, otherwise tempo.
3. Sprints: forward 5 s power at 200% of FTP or more; a run of windows starting a..b covers a..b+4; gaps under 5 s
   merged; 5-30 s; never on seconds another effort took.
4. Rolling windows count only with 50% data, else 0 (never meets a threshold).
5. Base (rest of the ride, outside efforts, not coasting): 30 s power zone of each second (HR zone without power);
   the most common zone, if it holds 50% or more: Z1 or below = Easy, Z2 = Steady Z2, Z3 = Tempo; otherwise Mixed.
   "Mixed" is a base description only, never a label.
6. Suggested label: check anaerobic, VO2 max, threshold, sweet spot, tempo in that order; a kind wins when its total
   time reaches 60 / 180 / 300 / 600 / 600 s and it has structure (one effort of 10 min or more, or 2 or more
   efforts all within 25% of their median length). If any effort other than a sprint exists without qualifying
   (a hard effort or a tempo/sweet spot block, structured or not): no suggestion (the athlete knows). Otherwise Easy (base Easy) or Endurance (base Steady Z2). Sprints alone don't block Easy or Endurance.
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
4. Quality level from the unrounded measured average: 88 to 94 sweet spot, 95 or more threshold, otherwise tempo (so
   87.5 and 94.5 are tempo). A block whose measured average is under 76% or over 105% is dropped.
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
4. Only standing-still stops (timer running) become "stop" sections; timer pauses never do. Sections are taken in
   start order, so a stop that starts before an overlapping terrain feature wins, and a stop inside a feature stays
   a marker in it.
5. Indoors or with no altitude: laps when there is more than one; else, for cycling with an FTP, steady blocks with
   the stretches between them as "unsteady" (one "unsteady" section when there are no blocks; the earlier block wins
   an overlap); else one "whole" section.
6. Per section: HR at start and end = mean of first and last 10 s; cadence without zeros; NP only for 300 s or
   more; drift for cycling sections of 1200 s or more (climbs included); peak 5 s; speed; temperature; W/kg; power
   zone. Section averages (power, HR, cadence) do not apply the 50% rule; section NP, peak 5 s and drift do.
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
7. Labels, in three groups: Training (easy, endurance, tempo, sweet spot, threshold, VO2 max, anaerobic), Tests
   (5-minute test, 20-minute test) and Rides and events (group, gran fondo, brevet, commute). Workouts use the
   Training and Tests groups.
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
3. Fitness line: current EF = median of the last 6 Endurance rides (no date cap). Baseline = 6 weeks starting on the first
   counting Endurance ride after the end of the last break of kind training_break, or the first Endurance ride ever
   (only that kind resets it), active only once the 6 weeks are complete, needing 5 rides. The watts part restarts when set HR changes. If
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
7. Intensity mix uses power zones when the ride has power and an FTP, otherwise HR zones. The tag check needs an FTP
   for the day. Tag check reads the first cycling session, each share over
   that metric's own total zone time; an open failed check holds back coaching for that ride until answered.
8. VO2 max: each ride's W/kg uses that ride's own weight; the estimate is the highest of days −41 to 0; none when
   empty.

### C.12 Data profile (`data_profile.py`)

1. Recovery norms: last 60 days, 20th-80th percentile and median, no minimum count.
2. Coverage: a duration of 2 h or more counts as real when the ride is at least that long; sprints don't count for
   60 s and up; each record reports its best real effort.
3. Typical rides: medians; label = athlete's tag, else suggested, else "untagged".
4. Aerobic trend: medians with counts, indoor and outdoor together. EF is the last 6 weeks against the 6 before;
   drift is the last 6 weeks only; durability is the single latest 10 kJ/kg reading; plus watts at set HR.
5. Capacity: last 6 tests. Load: 6 Monday-Sunday weeks with activity counts, 7-day load and usual.
6. Technique: all time, off days included; a ride qualifies with L/R balance or a left platform centre offset;
   median, low, high and ride count for cadence, left balance, left PCO, right PCO and standing % (rides with 0 s
   standing skipped).
7. `as_of(day)`: records, the aerobic summary and recovery norms as they stood on a day, so later rides never leak
   into an earlier note. Coverage, typical rides, capacity, load and technique are current.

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
5. Profile figures: cycling power records trimmed to 8 durations (5 s, 1, 5, 20, 60 min, 2, 4, 6 h) to keep the
   package small, plus EF this 6 weeks and the 6 before, and 6-week drift; counts written in words v2 sends the whole profile (Part B 19).
6. Day: 4- and 6-week bands, set HR, watts at set HR, EF, fitness line, recovery signal, conditions table.
7. Session fields: elapsed time, descent, average speed, average and max power, L/R balance, standing %, average
   and max HR, average and max temperature, effort breakdown line, per-lap and per-step figures, allowed tables,
   walking/hiking pace, cadence and steps, running power and grade-adjusted pace, off day, where RPE and feel came
   from, and what a short note leaves out.
8. Full notes: rides, runs, hikes, and walks of 6 km or 90 minutes; others short.
9. W′ used: kJ, and % of W′ with CP, sent as "W′ used" (`coach_package.py:293-300`).
10. Same workout: the last 3 earlier activities of any sport with the same Garmin workout name, off days and open tag
    checks left out.

### C.15 Coach replies (`coach_notes.py`)

1. Reply checked before saving; any failure refuses the whole reply: at most 8 questions; sections at most
   brief 1, standard 2, full 3; groups load, aerobic, pacing, efforts, technique, pattern; tables efforts, laps,
   workout steps (only those allowed); every figure key and table key must exist in the package; any profile
   proposal must pass that section's check.
2. A note goes stale when the label, notes, RPE, feel, off day, processing version or prompt version changes.
   v1 rewrote it without a new question round. v2: the activity shows the note is out of date and Get coaching
   writes a new one, keeping the old.

### C.16 Coach settings and profile (`profile.py`, `profile_models.py`, `onboarding.py`)

1. Input level: reviews only (v1's default; v2's is suggestions, JP 10 Dec): reviews and flags key changes, never suggests what to ride; questions: also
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
4. Step type "other" is written as active in the FIT file, so it is scored; to Garmin Connect it is sent as its own
   type 7, "other".

### C.18 Display only (never sent to the coach in v1; left out of v2, JP 10 Dec)

Gear combinations and ratios, gear changes, battery-low marks (under 50% or low/critical), Rally power phase and
peak power phase angles, running-dynamics colour bands (cadence 150/162/173/185, vertical ratio 6.0/7.4/8.6/10.1,
GCT balance 50.5/51.5), strength volume (reps × kg, bodyweight sets left out) and rest per set, seated time, ~25 extra health readings (sleep stages, overnight HR, SpO2, respiration, steps, floors,
daily max HR) on the health pages. Overnight HR, breathing rate and steps now go to the coach (Part B 16); sleep stages, SpO2 and floors stay stored only.

### C.19 Coach text rules from `prompts/coach_notes_v11.md` and `coach_flags_v2.md`

All carried into the Coaching methods tab, except the two wording rules Part B 17 changes on purpose.

## Part D. Every named constant

Read straight from v1's code at v1.1.1 (commit 1237691) by a script: every module-level name in capitals in every `.py` file in `app/`, `app/routes/`, `app/migrations/` and `tools/`, tuple assignments included, with the full value and v1's own comment. D3 carries each value over unless Part B lists a deliberate change. Files with no such constant are left out.

### `activity_data.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 44 | `BATTERY_LOW` | `{"low", "critical"}` | FIT battery_status worse than ok |
| 45 | `BATTERY_LOW_PCT` | `50` |  |

### `activity_format.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 13 | `FEEL_NAMES` | `activity_log.FEEL_CHOICES` |  |
| 35 | `BENEFITS` | `{ "RECOVERY": ("Recovery", "Low Aerobic"), "AEROBIC_BASE": ("Base", "Low Aerobic"), "TEMPO": ("Tempo", "High Aerobic"), "LACTATE_THRESHOLD": ("Threshold", "High Aerobic"), "VO2MAX": ("VO2 Max", "High Aerobic"), "ANAEROBIC_CAPACITY": ("Anaerobic Capacity", "Anaerobic"), # as Connect words it (Sofia's 10 Nov, 27 Nov) }` |  |
| 46 | `TRAINING_EFFECT_WORDS` | `((5.0, "Overreaching"), (4.0, "Highly Impacting"), (3.0, "Impacting"), (2.0, "Maintaining"), (1.0, "Some Benefit"), (0.0, "No Benefit"))` | fmt: skip |
| 177 | `KIND_UNITS` | `{"km": "km", "kph": "kph", "pace": "/km", "spm": "spm", "m": "m", "w": "W", "bpm": "bpm", "rpm": "rpm", "brpm": "brpm", "ml": "ml", "stride_m": "m", "cm_from_mm": "cm", "ms": "ms", "kg": "kg", "kj": "kJ", "kj_value": "kJ", "temp": "°C", "min": "min", "balance": "% left"}` | fmt: skip |

### `activity_log.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `TAG_GROUPS` | `[ ( "Training", [ ("easy", "Easy", "Recovery spin, Z1"), ("endurance", "Endurance", "Steady aerobic riding, Z2"), ("tempo", "Tempo", "Z3 efforts with rests"), ("sweet_spot", "Sweet spot", "Just below FTP, 88-94%"), ("threshold", "Threshold", "At FTP, 95-105%, or over-unders"), ("vo2max", "VO2 max", "Z5, 106-120%, with rests"), ("anaerobic", "Anaerobic", "Z6+, over 120%, short and hard"), ], ), ( "Tests", [ ("test_5min", "5-minute test", "Hardest 5 min you can hold"), ("test_20min", "20-minute test", "Hard, steady 20 min; sets FTP"), ], ), ( "Rides and events", [ ("group", "Group", "Unstructured, mixed efforts"), ("gran_fondo", "Gran fondo", "Mass-start sportive"), ("brevet", "Brevet", "Randonnée, 200 km or more"), ("commute", "Commute", "Riding to get somewhere, incl. city bike"), ], ), ]` |  |
| 51 | `TAGS` | `[key for _, tags in TAG_GROUPS for key, _, _ in tags]` |  |
| 52 | `TAG_NAMES` | `{key: name for _, tags in TAG_GROUPS for key, name, _ in tags}` |  |
| 53 | `TAG_LINES` | `{key: line for _, tags in TAG_GROUPS for key, _, line in tags}` |  |
| 54 | `TEST_TAGS` | `{"test_5min": "5min", "test_20min": "20min"}` |  |
| 55 | `TEST_SECONDS` | `{"5min": 300, "20min": 1200}` |  |
| 56 | `FEEL_CHOICES` | `[(0, "Very weak"), (25, "Weak"), (50, "Normal"), (75, "Strong"), (100, "Very strong")]` |  |
| 88 | `CHECK_ANSWERS` | `("off_day", "keep")` | the third answer, Change tag, is the log form (FIG-017) |
| 122 | `TEST_COLUMNS` | `"id, athlete_id, activity_id, test_date AS day, kind, power_w AS watts, lap_power_w AS lap_watts"` |  |

### `activity_page.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 42 | `SEMICIRCLE_DEG` | `180 / 2**31` |  |
| 48 | `STOP_MIN_S` | `timeline.STOP_MIN_S` |  |
| 49 | `STILL_KPH` | `timeline.STILL_KPH` |  |
| 50 | `JOIN_GAP_S` | `timeline.JOIN_GAP_S` |  |
| 618 | `_NO_TOTAL` | `{"calc.cumulative_s", "calc.step_type", "calc.target", "calc.score_pct"}` |  |

### `activity_store.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 19 | `SESSION_MESG` | `18` | Garmin's mesg_num for session (time_in_zone.reference_mesg) |
| 20 | `GEAR_EVENTS` | `("front_gear_change", "rear_gear_change")` |  |
| 21 | `STEADY_VI` | `1.1` | drift is a fair figure on a ride this steady |
| 254 | `GARMIN_PRODUCT_NAMES` | `{ "edge_1050": "Edge 1050", "epix_gen2_pro_47": "epix Pro (Gen 2) 47 mm", "epix_gen2_pro_51": "epix Pro (Gen 2) 51 mm", "hrm_pro_plus": "HRM-Pro Plus", "hrm_fit": "HRM-Fit", "hrm_dual": "HRM-Dual", "rally_200": "Rally 200", }` |  |
| 263 | `MAKER_NAMES` | `{"sram": "SRAM", "shimano": "Shimano", "favero": "Favero", "wahoo_fitness": "Wahoo"}` |  |
| 462 | `ACTIVITY_SELECT` | `"""SELECT a.id, a.athlete_id, a.garmin_id, a.start_utc, a.start_local, a.local_date, a.sport, a.sub_sport, a.indoor, a.name, a.course_name, a.duration_s, a.distance_m, a.fit_path, a.garmin_summary_json, a.imported_utc, l.tag, p.processing_version, p.error FROM activities a LEFT JOIN activity_processing p ON p.activity_id = a.id LEFT JOIN activity_log l ON l.activity_id = a.id"""` |  |

### `activity_zones.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 14 | `HR_BANDS` | `zones.HR_NAMES` |  |
| 15 | `POWER_BANDS` | `zones.POWER_NAMES` |  |
| 16 | `MIN_BAR_PCT` | `0.5` | an empty zone still shows the start of its bar |
| 60 | `CURVE_LABELS` | `(5, 60, 300, 1200, 3600, 7200)` | labelled durations; the longest is labelled too |
| 61 | `CURVE_CROWDED` | `0.15` | a label within this share of the width of the next one kept is dropped |
| 62 | `COMPARE` | `(("4w", "4 weeks", 28), ("3m", "3 months", 91), ("12m", "12 months", 365), ("all", "All", None))` |  |

### `athlete_profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `KINDS` | `("birth_date", "sex", "weight_kg", "max_hr")` |  |
| 24 | `SEXES` | `("female", "male")` | for TRIMP's weighting only (decision 0109) |
| 25 | `SOURCES` | `("settings", "onboarding", "weigh_in", "ride", "suggestion")` |  |
| 26 | `SOURCE_NAMES` | `{"weigh_in": "weigh-in"}` |  |
| 27 | `FIGURE_KINDS` | `{"max_hr": "max_hr_bpm", "weight_kg": "weight_kg"}` |  |

### `backup.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `BACKUP_HOUR` | `3` |  |
| 24 | `KEEP` | `30` |  |
| 25 | `PREFIX` | `"cyclotron-"` |  |
| 26 | `SUFFIX` | `".tar.gz"` |  |

### `calendar_view.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 25 | `VIEWS` | `("month", "week")` |  |
| 26 | `CATEGORIES` | `("workouts", "goals", "notes")` | the Calendar group of Filter by Category; sports are added per period |
| 27 | `SPORT_NAMES` | `{ "cycling": "Cycling", "running": "Running", "walking": "Walking", "hiking": "Hiking", "swimming": "Swimming", "strength_training": "Strength", }` |  |
| 36 | `STYLED` | `{"cycling", "running", "walking", "hiking", "strength_training"}` |  |

### `card_health.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 46 | `BAND_WORDS` | `{"EXCELLENT": "Excellent", "GOOD": "Good", "FAIR": "Fair", "POOR": "Poor"}` |  |
| 171 | `STATUS_POINT` | `{"BALANCED": "pt-balanced", "UNBALANCED": "pt-unbalanced", "LOW": "pt-low"}` |  |
| 353 | `WEIGHT_OVERLAYS` | `( ("bmi", "c-bmi", "BMI", "bmi", "ln-bmi", "", 1), ("fat", "c-fat", "Body fat", "body_fat_pct", "ln-fat", "%", 1), ("water", "c-water", "Body water", "body_water_pct", "ln-water", "%", 1), ("muscle", "c-muscle", "Muscle mass", "muscle_mass_kg", "ln-muscle", "kg", 1), ("bone", "c-bone", "Bone mass", "bone_mass_kg", "ln-bone", "kg", 1), ("visceral", "c-visceral", "Visceral fat", "visceral_fat_rating", "ln-visceral", "", 0), ("physique", "c-physique", "Physique rating", "physique_rating", "ln-physique", "", 0), )` |  |

### `card_pages.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 29 | `PAGES` | `{ "sleep": ("Sleep", "sleep"), "body-battery": ("Body Battery", "bb"), "hrv": ("HRV status", "hrv"), "resting-hr": ("Heart rate", "hr"), "load": ("Load", "load"), "intensity": ("Intensity mix", "mix"), "aerobic": ("Aerobic fitness", "aero"), "ftp": ("Estimated FTP", "power"), "vo2max": ("Cycling VO2 max", "vo2"), "stress": ("Stress", "stress"), "steps": ("Steps", "steps"), "weight": ("Weight", "weight"), "coach-data": ("What the coach reads", "table"), }` |  |
| 45 | `HEALTH_MENU` | `("sleep", "weight", "resting-hr", "stress", "body-battery", "hrv", "steps")` |  |

### `card_parts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 13 | `PERIODS` | `{"7d": ("7 Days", 7), "4w": ("4 Weeks", 28), "1y": ("1 Year", 52 * 7)}` |  |
| 14 | `DEFAULT_PERIOD` | `"4w"` |  |

### `card_training.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `POWER_RECORDS` | `(1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 18000)` |  |

### `cards.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `FOCUS_DAYS` | `28` | load line and intensity mix: 4 weeks |
| 18 | `SPORT_DAYS` | `7` |  |
| 20 | `RECENT` | `3` | Recent Activities on Home, as Connect |
| 23 | `SPORT_NOUNS` | `{ "cycling": ("Ride", "Rides"), "running": ("Run", "Runs"), "walking": ("Walk", "Walks"), "hiking": ("Hike", "Hikes"), "training": ("Session", "Sessions"), }` |  |
| 31 | `SPORT_NAMES` | `{ "cycling": "Cycling", "running": "Running", "walking": "Walking", "hiking": "Hiking", "training": "Strength", "swimming": "Swimming", }` |  |

### `coach_api.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 22 | `API_URL` | `"https://api.anthropic.com/v1/messages"` |  |
| 23 | `API_VERSION` | `"2026-10-21"` | EXT-ANT-001; none of its three breaking changes touch the coach's requests (P3 note 2) |
| 24 | `MODEL` | `"claude-sonnet-5-5"` |  |
| 27 | `EFFORTS` | `{"note": "high", "check": "medium", "flag": "medium", "onboarding": "medium", "key_test": "low"}` |  |
| 28 | `THINKING_TOKENS` | `12000` |  |
| 31 | `TIMEOUT` | `httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)` |  |
| 33 | `MAX_RETRIES` | `2` |  |
| 34 | `BACKOFF_S` | `0.5` |  |
| 35 | `MAX_RETRY_AFTER_S` | `60.0` |  |
| 36 | `RETRY_STATUSES` | `frozenset({429, 500, 502, 503, 504, 529})` |  |
| 37 | `SPEND_LIMIT_PREFIX` | `"you have reached your specified api usage limits"` |  |
| 38 | `SPEND_CAP_CODE` | `"enforced_spend_limit_reached"` |  |
| 282 | `SCHEMA_KEYWORDS` | `frozenset( {"type", "properties", "required", "additionalProperties", "items", "enum", "const", "anyOf", "allOf", "$ref", "$defs", "definitions", "default", "description", "title", "format", "pattern", "minItems"} )` | fmt: skip |
| 286 | `NAMED_MAPS` | `("properties", "$defs", "definitions")` |  |
| 287 | `LIMIT_WORDS` | `{ "minLength": "at least {} characters", "maxLength": "at most {} characters", "minimum": "at least {}", "maximum": "at most {}", "minItems": "at least {} items", "maxItems": "at most {} items", }` |  |
| 296 | `MAX_OPTIONAL` | `24` |  |
| 297 | `MAX_UNIONS` | `16` |  |

### `coach_messages.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `MAX_LENGTH` | `2000` |  |
| 17 | `RECENT_THREADS` | `5` |  |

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

### `coach_timeline.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 15 | `FIELDS` | `{**timeline.FIELDS, "temp": "temperature_c", "fractional_cadence": "fractional_cadence_rpm"}` |  |
| 16 | `PACE_SPORTS` | `("running", "hiking", "walking")` |  |
| 17 | `CLIMBPRO_START` | `1` | Garmin's climb_pro_event: approach 0, start 1, complete 2 |
| 17 | `CLIMBPRO_COMPLETE` | `2` | Garmin's climb_pro_event: approach 0, start 1, complete 2 |
| 18 | `KIND_NAMES` | `{ "climb": "Climb", "rise": "Short rise", "descent": "Descent", "drop": "Short drop", "flat": "Flat", "stop": "Stop", "lap": "Lap", "step": "Step", "steady": "Steady block", "unsteady": "Between steady blocks", "whole": "Whole activity", }` |  |
| 31 | `LEVEL_NAMES` | `{"z2": "Garmin Z2", "tempo": "tempo", "sweet_spot": "sweet spot", "threshold": "threshold"}` |  |

### `config.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 9 | `HISTORY_DAYS` | `90` |  |
| 13 | `HEALTH_WINDOW_START_HOUR` | `6` |  |
| 14 | `HEALTH_WINDOW_END_HOUR` | `10` |  |
| 15 | `HEALTH_INTERVAL_MIN` | `15` |  |
| 18 | `OPEN_SYNC_MIN_GAP_MIN` | `15` |  |
| 21 | `KEY_EXPIRY_WARNING_DAYS` | `7` |  |

### `connect_delivery.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 34 | `PENDING_MAX` | `timedelta(minutes=30)` | a sign-in left waiting for its code longer than this is dropped |
| 35 | `CALENDAR_DAYS` | `14` | EXT-GCN-007: today and the next 14 days |
| 36 | `CYCLING` | `{"sportTypeId": 2, "sportTypeKey": "cycling"}` |  |
| 37 | `STEP_TYPE` | `{ # CycloTron's step type: Connect's stepType (c-wkt 2, 4) "warmup": (1, "warmup"), "cooldown": (2, "cooldown"), "active": (3, "interval"), "recover": (4, "recovery"), "rest": (5, "rest"), "other": (7, "other"), }` |  |
| 45 | `END` | `{ # duration kind: Connect's endCondition and endConditionCompare (c-wkt 10.1) "lap_press": (1, "lap.button", None), "time": (2, "time", None), "distance": (3, "distance", None), "calories": (4, "calories", None), "power_below": (5, "power", "lt"), "power_above": (5, "power", "gt"), "hr_below": (6, "heart.rate", "lt"), "hr_above": (6, "heart.rate", "gt"), }` |  |
| 55 | `TARGET` | `{ # target kind: Connect's workoutTargetType (c-wkt 10.2) "open": (1, "no.target"), "power_zone": (2, "power.zone"), "power_pct_ftp": (2, "power.zone"), "cadence": (3, "cadence"), "hr_zone": (4, "heart.rate.zone"), "hr_pct_max": (4, "heart.rate.zone"), "speed": (5, "speed.zone"), }` |  |
| 64 | `SIGN_IN_ERRORS` | `{ GarminConnectAuthenticationError: "Garmin refused the email or password.", GarminConnectTooManyRequestsError: "Garmin refused too many sign-in attempts; try again later.", }` |  |

### `data_profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 34 | `RECORD_SECONDS` | `metrics.BEST_EFFORT_SECONDS` | one list of durations (ACT-RIDE-009, G12) |
| 35 | `WINDOWS` | `{"all": None, "90d": 90, "6w": 42}` |  |
| 36 | `TYPICAL_DAYS` | `42` |  |
| 37 | `NORM_DAYS` | `60` |  |
| 38 | `LOAD_WEEKS` | `6` |  |
| 39 | `TECHNIQUE_READY_RIDES` | `5` |  |

### `db.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `ATHLETE` | `"""SELECT a.*, g.key_enc, g.key_expires_date, g.history_done, g.last_activity_sync_utc, g.last_health_attempt_utc, g.health_done_date, g.weigh_ins_fetched_date FROM athletes a LEFT JOIN garmin_links g ON g.athlete_id = a.id"""` |  |

### `display.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 81 | `STEP_TYPES` | `{ "warmup": "Warm-up", "cooldown": "Cool-down", "active": "Active", "rest": "Rest", "recovery": "Recovery", "interval": "Interval", "other": "Other", }` |  |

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

### `fit_reader.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `ACTIVITY_FILE` | `4` | file_id.type for an activity file (Garmin's file type list) |
| 24 | `_KEY_TO_NAME` | `{m["messages_key"]: m["name"] for m in Profile["messages"].values()}` |  |

### `fit_schema.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 27 | `STORED_MESSAGES` | `( "activity", "session", "lap", "length", "record", "event", "split", "split_summary", "set", "workout", "workout_step", "device_info", "user_profile", "zones_target", "time_in_zone", "climb_pro", "segment_lap", "hrv", "gps_metadata", "sport", "device_settings", "training_settings", "battery", "device_aux_battery_info", "timestamp_correlation", "training_file", "file_creator", )` |  |
| 59 | `HANDLED_ELSEWHERE` | `("file_id", "developer_data_id", "field_description", "hr")` |  |
| 62 | `FILE_LEVEL` | `("activity", "session")` |  |
| 67 | `BIT_FIELD_TYPES` | `frozenset( { "message_index", # bit 15 = selected, bits 0-11 = index "left_right_balance", # bit 7 = right, bits 0-6 = percent "left_right_balance_100", # bit 15 = right, bits 0-13 = percent * 100 "activity_class", # bit 7 = athlete, bits 0-6 = level "device_index", # 0 = creator, other numbers are sensors "user_local_id", # ranges, not names "workout_capabilities", # flags "auto_activity_detect", # flags "localtime_into_day", # seconds "workout_hr", # 0-100 = % of max HR, above 100 = bpm + 100 "workout_power", # 0-1000 = % of FTP, above 1000 = watts + 1000 } )` |  |
| 84 | `NUMERIC_BASED_ENUMS` | `frozenset( {"battery_status", "exercise_category", "fit_base_type", "fit_base_unit", "manufacturer", "mesg_num", "set_type"} )` |  |
| 88 | `TIME_UTC` | `"date_time"` |  |
| 89 | `TIME_LOCAL` | `"local_date_time"` |  |
| 90 | `FIT_EPOCH_S` | `631065600` | 1989-12-31T00:00:00Z as a Unix time |
| 91 | `RELATIVE_TIME_BELOW` | `0x10000000` | FIT: a date_time below this is seconds since device power-up |
| 94 | `UNIT_SUFFIX` | `{ "": None, "%": "_pct", "percent": "_pct", "% or bpm": None, "% or watts": None, "depends on sensor": None, "Breaths/min": "_brpm", "C": "_c", "Flow": "_flow", "J": "_j", "L/min": "_l_per_min", "OTUs": "_otus", "Pa": "_pa", "V": "_v", "bar/min": "_bar_per_min", "bpm": "_bpm", "calories": "_kcal", # FIT's calories are kilocalories "counts": "_counts", "cycles": "_cycles", "degrees": "_deg", "g/dL": "_g_per_dl", "hr": "_h", "if": None, # intensity factor: no unit "J/kg": "_j_per_kg", "kGrit": "_kgrit", "kcal": "_kcal", "kg": "_kg", "km": "_km", "lengths": "_lengths", "m": "_m", "m/s": "_mps", "mS": "_millisiemens", "min": "_min", "minutes": "_min", "mm": "_mm", "ms": "_ms", "pushes": "_pushes", "pushes/min": "_pushes_per_min", "reps": "_reps", "rpm": "_rpm", "s": "_s", "semicircles": "_semicircles", "steps": "_steps", "strides": "_strides", "strides/min": "_strides_per_min", "strokes": "_strokes", "strokes / length": "_strokes_per_length", "strokes/length": "_strokes_per_length", "strokes/lap": "_strokes_per_lap", "strokes/min": "_strokes_per_min", "swim_stroke": None, # Garmin's profile names the type as the unit here "tss": None, # training stress score: no unit "watts": "_w", "years": "_years", }` |  |
| 151 | `SEMICIRCLE_TO_DEG` | `"180.0 / 2147483648.0"` |  |
| 196 | `SQL_TYPE` | `{ "time_utc": "TEXT", "time_local": "TEXT", "enum": "INTEGER", "bool": "INTEGER", "text": "TEXT", "blob": "BLOB", "raw": "INTEGER", "int": "INTEGER", "real": "REAL", }` |  |
| 377 | `UTC_CHECK` | `"{c} IS strftime('%Y-%m-%dT%H:%M:%SZ', {c})"` |  |
| 378 | `LOCAL_CHECK` | `"{c} IS strftime('%Y-%m-%dT%H:%M:%S', {c})"` |  |
| 381 | `NOTE_KINDS` | `( "decode_error", # Garmin's SDK stopped with an error; what came before it is stored "not_activity", # file_id says the file isn't an activity file; nothing else is stored "not_stored_message", # a documented message with no table yet (a migration adds one) "extra_file_id", # more than one file_id message; the first is used "relative_time", # a date_time below FIT's minimum: seconds since power-up, not a date; left blank "unexpected_array", # several values for a field the profile defines as single; left blank "unexpected_value", # a value the column can't hold (e.g. bool not 0 or 1); left blank )` |  |

### `fit_store.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 14 | `FIT_READER_VERSION` | `2` | 2: sessions span start_time + total_elapsed_time (0.9.3) |
| 16 | `_FIT_EPOCH` | `datetime(1989, 12, 31, tzinfo=UTC)` |  |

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

### `ftp.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 18 | `TEST_FACTOR` | `0.95` |  |

### `garmin_figures.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 13 | `SUMMARY_KEYS` | `{ "training_load": "activityTrainingLoad", "moderate_intensity_min": "moderateIntensityMinutes", "vigorous_intensity_min": "vigorousIntensityMinutes", "body_battery_change": "differenceBodyBattery", "sweat_loss_ml": "waterEstimated", "resting_calories_kcal": "bmrCalories", "calories_consumed_kcal": "caloriesConsumed", "fluid_consumed_ml": "waterConsumed", "moving_time_s": "movingDuration", # seconds (0.9.5) "training_effect_label": "trainingEffectLabel", # Garmin's word for the primary benefit, e.g. TEMPO (0.9.5) }` |  |
| 25 | `WHOLE` | `("moderate_intensity_min", "vigorous_intensity_min", "body_battery_change")` |  |
| 26 | `KILOJOULES` | `("calories_consumed_kcal",)` |  |
| 27 | `TEXT` | `("training_effect_label",)` |  |
| 30 | `GARMIN_KJ_PER_KCAL` | `4.19` |  |

### `icons.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 8 | `P` | `{ # Cycling: JP's own light-cycle design (1 Dec), traced from his drawing; the inner lines filled, the solid # body left open, then 60% as wide and 150% as tall so it fills the box like the other icons (JP's choices). "ride": ( [ ( "M659.0 -230.8C658.6 -231.0 656.6 -231.6 654.8 -232.2C646.1 -234.8 636.8 -240.8 630.1 -248.0C623.8 -254.5 620.1 -260.5 613.3 -275.5C611.7 -279.0 608.9 -284.1 607.1 -287.0C605.3 -289.8 598.8 -300.3 592.7 -310.2C584.3 -324.0 579.5 -331.2 572.5 -340.2C550.1 -369.5 523.3 -400.0 506.3 -415.7C476.2 -443.4 426.6 -479.0 386.5 -501.6C367.8 -512.1 363.2 -515.0 362.6 -516.5C361.0 -520.0 362.2 -526.0 366.3 -534.8C371.6 -546.0 381.5 -561.4 392.3 -574.9C414.3 -602.4 436.1 -619.3 465.3 -631.5C473.5 -634.9 480.4 -636.0 494.9 -636.0L506.2 -636.2L507.3 -633.8C509.2 -629.7 509.7 -618.2 508.1 -614.7C506.8 -611.6 497.5 -606.0 487.3 -602.1C478.9 -598.9 475.1 -596.4 459.8 -583.7C451.7 -576.9 444.1 -569.4 437.6 -562.2C431.2 -555.2 423.8 -545.4 422.5 -542.4C420.7 -538.2 421.4 -537.3 427.5 -535.1C430.3 -534.2 436.3 -532.1 440.7 -530.6C469.8 -520.3 509.4 -503.2 528.7 -492.3C551.8 -479.2 584.0 -456.5 602.3 -440.4C609.0 -434.4 615.7 -426.8 618.1 -422.2L619.6 -419.4L619.9 -400.8C620.0 -383.8 620.2 -381.3 621.1 -371.7C623.7 -347.5 625.1 -340.8 630.4 -328.2C638.3 -309.0 646.0 -298.8 656.3 -294.0C658.9 -292.8 661.7 -292.3 668.9 -292.3L678.3 -292.2L683.1 -295.8C688.3 -299.5 689.6 -301.0 693.4 -307.3C696.2 -312.0 702.4 -326.4 705.9 -336.6C708.4 -343.8 711.2 -356.8 712.6 -367.0C714.4 -379.8 714.6 -404.0 713.0 -417.5C709.6 -448.0 699.1 -475.5 685.9 -488.4C679.4 -494.7 676.5 -495.9 667.9 -496.0L660.3 -496.0L654.2 -492.5C649.7 -489.8 647.4 -488.8 644.9 -488.7L641.7 -488.7L640.6 -492.0C637.7 -500.7 633.0 -524.1 633.0 -530.2C632.9 -536.6 635.5 -540.6 643.3 -546.4C652.4 -553.3 654.0 -553.8 665.8 -553.9C677.2 -553.9 678.5 -553.7 686.2 -548.8C699.4 -540.8 710.5 -525.6 720.2 -502.7C729.8 -480.2 735.6 -456.8 739.3 -426.2C740.3 -418.5 740.3 -416.7 740.5 -396.9C740.7 -372.6 740.4 -366.9 738.4 -351.5C736.1 -333.8 732.6 -317.0 728.5 -303.3C724.1 -288.9 709.6 -257.4 703.1 -248.4C698.0 -241.3 690.4 -235.5 682.4 -232.5C678.9 -231.2 661.2 -229.8 659.0 -230.8ZM290.9 -252.0C277.0 -254.4 261.2 -266.4 251.8 -281.7C247.3 -288.9 240.9 -301.5 237.5 -309.8C230.2 -327.3 224.8 -348.8 221.7 -372.6C219.6 -388.8 219.3 -395.4 219.5 -419.4C219.7 -439.0 219.8 -441.8 220.7 -449.5C223.0 -470.5 226.7 -488.5 232.1 -505.2C244.6 -544.2 261.0 -567.3 282.4 -576.2C288.4 -578.6 301.1 -578.4 306.8 -575.7C313.9 -572.4 325.4 -562.9 328.6 -557.7C330.5 -554.4 331.1 -549.6 330.2 -544.1C328.7 -535.1 324.3 -519.3 320.9 -510.9L318.7 -505.5L316.1 -508.5C313.6 -511.3 310.1 -514.8 307.3 -517.2C302.3 -521.5 286.0 -521.4 277.8 -517.0C270.1 -513.0 259.1 -494.0 253.9 -475.3C251.8 -468.2 248.8 -453.3 247.6 -444.6C246.8 -438.6 246.8 -436.8 246.8 -415.8L246.8 -393.3L248.2 -384.9C251.0 -367.7 254.9 -354.8 261.3 -340.5C266.6 -328.8 269.5 -324.9 276.5 -319.8C282.0 -315.9 284.2 -315.3 294.2 -316.0C303.8 -316.7 306.2 -317.4 311.0 -321.6C322.3 -331.8 330.7 -350.1 335.9 -375.3C338.7 -389.4 339.3 -397.8 339.7 -429.0C339.8 -438.6 340.0 -447.3 340.1 -448.2C340.3 -450.0 340.9 -450.0 350.3 -447.8C355.7 -446.5 382.7 -437.0 395.3 -431.7C410.7 -425.5 434.3 -413.2 443.1 -407.1C444.8 -405.9 449.1 -403.3 452.6 -401.5C467.4 -393.9 481.6 -383.8 495.2 -371.7C498.0 -369.3 502.5 -365.7 505.2 -363.9C510.5 -360.2 515.8 -354.9 518.1 -350.8C521.1 -345.8 523.1 -335.4 523.3 -325.0C523.4 -316.5 523.2 -316.2 516.4 -317.0C510.7 -317.4 507.7 -318.6 496.3 -324.8C486.3 -330.2 473.0 -334.5 455.6 -338.1C446.0 -340.2 424.7 -341.0 416.1 -339.6C395.2 -336.5 376.4 -324.6 352.7 -299.8C345.0 -291.8 344.9 -291.8 341.9 -284.5C338.6 -276.5 336.8 -273.2 333.1 -268.5C328.3 -262.5 323.5 -258.6 316.2 -255.0C310.7 -252.5 297.7 -250.8 290.9 -252.0ZM592.0 -560.4C586.0 -562.3 583.7 -563.6 576.8 -569.1C572.5 -572.6 572.7 -571.8 572.0 -586.9C570.9 -611.1 567.5 -625.7 559.7 -639.6C553.9 -649.9 545.9 -658.8 539.5 -662.2C530.3 -667.1 500.0 -670.5 486.6 -668.4C479.9 -667.3 478.0 -667.8 476.8 -670.8C476.0 -672.9 475.1 -680.6 475.3 -683.2C475.8 -687.4 482.3 -693.8 491.0 -698.6C501.7 -704.4 512.2 -706.3 529.2 -705.6C547.6 -704.8 553.3 -701.7 565.3 -686.1C580.1 -666.8 590.6 -642.0 594.4 -617.4C595.5 -610.5 595.6 -608.7 595.9 -593.4C596.2 -584.1 596.2 -573.2 596.0 -568.7L595.7 -560.4L594.4 -560.2C593.7 -560.1 592.6 -560.2 592.0 -560.4Z", False, ) ], "0 -960 960 960", ), "run": ( "M482-425 237-181q-8.8 9-20.9 9-12.1 0-21.1-9.05-9-9.06-9-21.5 0-12.45 9-21.45l387-386H440v50q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-80q0-12.75 8.63-21.38Q397.25-670 410-670h198q12.09 0 23.04 5Q642-660 650-652l123 121q23 23 52.5 37t61.5 20q12.95 2.25 22.48 11.62Q919-453 917-440q-2 14-12.5 21t-24.5 5q-41-6-77.5-22.5T736-484l-46-46-114 114 58 58q11 11 9 25t-15 22L444-204q-11 6-23.12 2.89-12.12-3.11-18-14Q397-226 400-238t14-18l150-87-82-82ZM790-650q-28.52 0-49.26-20.59T720-720.09q0-28.91 20.74-49.41Q761.48-790 790-790t49.26 20.59Q860-748.82 860-719.91t-20.74 49.41Q818.52-650 790-650Z", "160 -830 780 780", ), "walk": ( "M419-378 345-63q-2 11-10.33 17t-19.19 6Q301-40 291.5-51T285-76l109-550-101 43v103q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.82-8.91-9-8.92-9-22.09v-122q0-9.33 4.88-16.72 4.87-7.39 13.12-11.28l174.29-73.22Q438-710 453.5-711.5T484-710q17 3 29.5 10.87Q526-691.25 534-679l42 66q16 24 35.5 43t42.5 33q17 10 34.5 16t36.5 9q12.11 2.25 20.05 10.87 7.95 8.63 7.95 21.38 0 12.75-8.78 21.25T723-452q-59-7-105.5-35.5T533-568l-38 152 82 74q5 4.55 7.5 10.24T587-320v250q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63Q527-57.25 527-70v-210l-108-98Zm121.08-376q-30.08 0-51.58-21.42t-21.5-51.5q0-30.08 21.42-51.58t51.5-21.5q30.08 0 51.58 21.42t21.5 51.5q0 30.08-21.42 51.58t-51.5 21.5Z", "0 -960 960 960", ), "strength": ( "M268-650 147-529q-9 9-21 9t-21-9q-8-8-8.5-20.5T104-571l36-37-35-35q-9-9-9-21t9-21l64-64-21-21q-9-9-9-21t9-21q8-8 20.5-8.5T190-813l22 21 63-63q9-9 21-9t21 9l35 35 37-36q9-8 21-8t21 9q9 9 9 21t-9 21L310-692l382 382 121-121q9-9 21-9t21 9q8 8 8.5 20.5T856-389l-36 37 35 35q9 9 9 21t-9 21l-65 65 21 21q9 9 9 21t-9 21q-9 9-21 9t-21-9l-21-21-63 63q-9 9-21 9t-21-9l-35-35-37 36q-9 8-21 8t-21-9q-9-9-9-21t9-21l121-121-382-382Z", "0 -960 960 960", ), "other": ( "M390-860q-12.75 0-21.37-8.68-8.63-8.67-8.63-21.5 0-12.82 8.63-21.32 8.62-8.5 21.37-8.5h180q12.75 0 21.38 8.68 8.62 8.67 8.62 21.5 0 12.82-8.62 21.32-8.63 8.5-21.38 8.5H390Zm90.18 447q12.82 0 21.32-8.63 8.5-8.62 8.5-21.37v-170q0-12.75-8.68-21.38-8.67-8.62-21.5-8.62-12.82 0-21.32 8.62-8.5 8.63-8.5 21.38v170q0 12.75 8.68 21.37 8.67 8.63 21.5 8.63ZM480-81q-74 0-139.5-28.5T226-187q-49-49-77.5-114.5T120-441q0-74 28.5-139.5T226-695q49-49 114.5-77.5T480-801q67 0 126 22.5T711-716l30-30q9-9 21-9t21 9q9 9 9 21t-9 21l-30 30q36 40 61.5 97T840-441q0 74-28.5 139.5T734-187q-49 49-114.5 77.5T480-81Zm0-60q125 0 212.5-87.5T780-441q0-125-87.5-212.5T480-741q-125 0-212.5 87.5T180-441q0 125 87.5 212.5T480-141Zm0-299Z", "0 -960 960 960", ), "hike": ( "M420-379 351-65q-2 11-11 18t-20 7q-15 0-24.5-11.5T289-77l114-583q5-24 23-37t38-13q20 0 37.5 9t28.5 26l39 64q19 32 52.5 57t78.5 39v-55q0-8 6-14t14-6q8 0 14 6t6 14v510q0 8-6 14t-14 6q-8 0-14-6t-6-14v-394q-51-11-96-39t-80-69l-29 145 76 72q5 5 7 10.5t2 11.5v253q0 13-8.5 21.5T550-40q-13 0-21.5-8.5T520-70v-214l-100-95Zm-150-69-46-9q-12-2-18.5-12.5T201-492l30-157q5-29 31-44.5t57-9.5q12 2 19 13t5 23l-38 195q-2 12-12.5 19t-22.5 5Zm260-306q-30 0-51.5-21.5T457-827q0-30 21.5-51.5T530-900q30 0 51.5 21.5T603-827q0 30-21.5 51.5T530-754Z", "0 -960 960 960", ), }` |  |
| 41 | `CLS` | `{ "ride": "ic-ride", "run": "ic-run", "walk": "ic-walk", "strength": "ic-strength", "hike": "ic-hike", "other": "ic-other", }` |  |
| 52 | `FLIP` | `{"strength"}` |  |
| 66 | `UI` | `{ "weigh": "M480.5-489q50.5 0 84-33.5t33.5-84q0-50.5-33.5-84.5t-84-34q-50.5 0-84.5 34t-34 84.5q0 50.5 34 84t84.5 33.5ZM417-587q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6Zm63 0q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6Zm63 0q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6ZM180-120q-24 0-42-18t-18-42v-600q0-24 18-42t42-18h600q24 0 42 18t18 42v600q0 24-18 42t-42 18H180Zm0-60h600v-600H180v600Zm0-600v600-600Z", "goal": "M260-429v279q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-620q0-12.75 8.63-21.38Q217.25-800 230-800h289q10.5 0 18.75 6.5T548-776l14 62h208q12.75 0 21.38 8.62Q800-696.75 800-684v310q0 12.75-8.62 21.37Q782.75-344 770-344H568q-10.5 0-18.75-6T539-367l-14-62H260Z", "prev": "m406-481 177 177q9 9 8.5 21t-9.5 21q-9 9-21.5 9t-21.5-9L341-460q-5-5-7-10t-2-11q0-6 2-11t7-10l199-199q9-9 21.5-9t21.5 9q9 9 9 21.5t-9 21.5L406-481Z", "next": "M530-481 353-658q-9-9-8.5-21t9.5-21q9-9 21.5-9t21.5 9l198 198q5 5 7 10t2 11q0 6-2 11t-7 10L396-261q-9 9-21 8.5t-21-9.5q-9-9-9-21.5t9-21.5l176-176Z", "add": "M450-450H230q-12.75 0-21.37-8.68-8.63-8.67-8.63-21.5 0-12.82 8.63-21.32 8.62-8.5 21.37-8.5h220v-220q0-12.75 8.68-21.38 8.67-8.62 21.5-8.62 12.82 0 21.32 8.62 8.5 8.63 8.5 21.38v220h220q12.75 0 21.38 8.68 8.62 8.67 8.62 21.5 0 12.82-8.62 21.32-8.63 8.5-21.38 8.5H510v220q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-220Z", "caret": "M464-376 306-533q-2-2-3.5-4.76-1.5-2.77-1.5-5.92 0-6.32 4.13-10.82 4.12-4.5 10.87-4.5h328q6.75 0 10.88 4.64 4.12 4.63 4.12 10.81 0 1.55-5 10.55L496-376q-3 3-7.06 5t-8.94 2q-4.87 0-8.94-2-4.06-2-7.06-5Z", }` | fmt: skip |
| 83 | `SPORT_ICON` | `{"cycling": "ride", "running": "run", "walking": "walk", "hiking": "hike", "training": "strength"}` |  |
| 92 | `CARD_ICON` | `{ # Calendar Add menu and pop-ups (feature 1 mock-ups, locked 9 Dec) "workout": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 18V12h4v6M10 18V6h4v12M17 18v-8h4v8"/></svg>', "note": '<svg class="card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5"/></svg>', "note-menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5"/></svg>', "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>', "sleep": '<svg class="card-icon ic-sleep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 14A8 8 0 1 1 10 4a6 6 0 0 0 10 10z"/></svg>', "bb": '<svg class="card-icon ic-bb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="6" y="4" width="12" height="17" rx="2"/><path d="M10 2h4M9 14h6M9 10h6"/></svg>', "hrv": '<svg class="card-icon ic-hrv" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 12h4l2-5 3 10 2-5h7"/></svg>', "hr": '<svg class="card-icon ic-hr" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-3 4.5 4.5 0 0 1 8 3c0 6-8 11-8 11z"/></svg>', "power": '<svg class="card-icon ic-power" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>', "vo2": '<svg class="card-icon ic-vo2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 18a8 8 0 1 1 14 0"/><path d="M12 14l4-5"/></svg>', "stress": '<svg class="card-icon ic-stress" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/></svg>', "steps": '<svg class="card-icon ic-steps" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><ellipse cx="8" cy="8" rx="3" ry="5"/><ellipse cx="16" cy="14" rx="3" ry="5"/></svg>', "load": '<svg class="card-icon ic-load" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 17l5-6 4 3 5-7 4 4"/></svg>', "mix": '<svg class="card-icon ic-mix" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="8" cy="9" r="4"/><circle cx="16" cy="9" r="4"/><circle cx="12" cy="16" r="4"/></svg>', "aero": '<svg class="card-icon ic-aero" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/></svg>', "coach": '<svg class="card-icon ic-coach" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg>', "table": '<svg class="card-icon ic-other" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 5h16v14H4zM4 10h16M4 15h16M10 5v14"/></svg>', "consistency": '<svg class="card-icon ic-sleep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M7 4v16M12 6v12M17 4v14"/></svg>', "break": '<svg class="card-icon ic-mix" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 5v14M15 5v14"/></svg>', }` | fmt: skip |

### `intensity.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 14 | `BANDS` | `( ("above", "Above threshold", "z5"), ("high", "High aerobic", "z4"), ("low", "Low aerobic", "z2"), )` |  |
| 20 | `MIXES` | `("pyramidal", "polarised", "threshold")` |  |
| 23 | `RANGES` | `{ "pyramidal": {"low": (65, 85), "high": (12, 28), "above": (3, 10)}, "polarised": {"low": (72, 85), "high": (0, 10), "above": (10, 20)}, "threshold": {"low": (40, 60), "high": (35, 55), "above": (0, 12)}, }` |  |
| 31 | `SHIFT_POINTS` | `1.5` |  |

### `load.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `WEIGHTING` | `{"male": (0.64, 1.92), "female": (0.86, 1.67)}` | Banister's k = a x e^(b HRr) |

### `maps.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 13 | `SETTING` | `"maptiler_key"` |  |
| 15 | `TILES` | `"https://api.maptiler.com/maps/basic-v2-dark/{z}/{x}/{y}{r}.png"` |  |
| 16 | `TILE_SIZE` | `512` |  |
| 17 | `ATTRIBUTION` | `'<a href="https://www.maptiler.com/copyright/">&copy; MapTiler</a> ' '<a href="https://www.openstreetmap.org/copyright">&copy; OpenStreetMap contributors</a>'` |  |
| 21 | `LOGO` | `"https://api.maptiler.com/resources/logo.svg"` |  |
| 22 | `KEY_PATTERN` | `re.compile(r"[A-Za-z0-9_.\-]{8,200}")` |  |

### `metrics.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 29 | `BEST_EFFORT_SECONDS` | `[1, 2, 5, 10, 15, 20, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 14400, 18000, 21600]` |  |
| 30 | `DURABILITY_KJ_PER_KG` | `[10, 20, 30, 40]` | v2 adds `15` (`[10, 15, 20, 30, 40]`, 16 Dec 2026 on JP's yes) |
| 31 | `DURABILITY_SECONDS` | `[300, 1200]` |  |
| 32 | `NP_WINDOW_S` | `30` |  |
| 111 | `LAST_HOUR_MIN_S` | `3 * 3600` |  |
| 112 | `LAST_HOUR_BAND_BPM` | `4` | as watts at set HR (progress.WHR_BAND_BPM) |

### `onboarding.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 25 | `KICKOFF` | `"Start onboarding."` |  |
| 26 | `REPLY_TOKENS` | `1500` | the reply itself; coach_api adds room for thinking |
| 27 | `HISTORY_DAYS` | `90` |  |
| 34 | `API_ROLES` | `{"athlete": "user", "coach": "assistant"}` |  |
| 35 | `STORED_ROLES` | `{api: stored for stored, api in API_ROLES.items()}` |  |
| 171 | `SECTION_LIST` | `'Text sections ("content" is short note-style lines):\n' + "\n".join(f"- {key}: {profile.SECTIONS[key]}" for key in profile.TEXT_SECTIONS) + '\nData sections ("data" is an object in exactly this shape; save the whole section each time):\n' '- current_training: {"company": "solo"\|"group"\|"mixed"\|null, "notes": "note-style lines"}\n' '- availability: {"days": ["Monday", ...], "long_day": "Saturday" or null}\n' '- injuries: {"injuries": [{"area": "", "status": "current"\|"past", "notes": ""}], "none": true/false, "notes": ""}\n' '- training_preferences: {"style": "structured"\|"unstructured"\|"mixed"\|null, "intensity_mix": "pyramidal"\|"polarised"\|"threshold"\|null, "notes": "note-style lines"}\n' '- other_activities: {"activities": [{"name": "walking", "notes": ""}]}\n' '- indoor_setup: {"trainer": "", "power_source": "", "erg": true/false/null}\n' '- kit: {"bikes": [{"name": "", "power_meter": true/false, "notes": "", "fit": "the bike\'s fit numbers as given, or empty"}]}\n' '- goals: {"goals": [{"type": "metric"\|"event"\|"general", "measure": ' + "\|".join(f'"{m}"' for m in profile.MEASURES) + ' or null, "target": "", "by": "YYYY-MM-DD" or null, "text": "short note, or empty if the other fields say it"}]}'` |  |
| 187 | `SYSTEM` | `"""You are the coach in CycloTron, a private, self-hosted coaching app for serious athletes who record their training with Garmin. This conversation is the athlete's onboarding. The athlete is {username}. Today is {today}. Tone: friendly and serious, for serious athletes. No gamification, no hype, no emoji, no flattery. Plain, direct English. Acknowledge each answer in one sentence, then move on. Ask one thing at a time. Write plain text only: no HTML, no markdown headings or bold. For a list, put each item on its own line starting with "- ". Don't add disclaimers. Stay on track kindly but firmly. If the athlete asks something unrelated to onboarding, say they can note it on their Coach profile or in an activity's notes once onboarding is done, then return to the current question. There is no time limit. Garmin first for activities. This is what the synced activities show, plus the figures CycloTron holds. Open by showing it briefly and asking the athlete to confirm or correct it. Never ask again for anything listed here. Age, weight, max heart rate and FTP are kept by CycloTron, not taken from Garmin; if any are missing, ask for them right after the opening confirmation, one at a time: date of birth (input "date", field "birth_date"), weight in kg (input "number", field "weight_kg"), max heart rate the athlete trusts (input "number", field "max_hr"). When a later question touches something Garmin already shows (devices, sensors, training days), first list what's on record as "- " lines, then ask only for what's missing or to confirm. {garmin} Then cover, in this order, adapting to what the athlete says: 1. Sport background: first ask which sports they have done seriously before, as tickable choices (input "choices", multiple true, field "none"; one choice per sport, e.g. cycling, running, track and field, swimming, triathlon, team sports, gym, other), then ask for the detail in their own words. Background holds past sport only: what they do now goes in other_activities, never in background. 2. Current riding and a typical week: days free, alone or in groups. 3. Indoor setup: list the sensors seen on indoor rides, then ask which trainer it is, which power source they use indoors, and whether the trainer can run ERG. An unpowered trainer doesn't show in the files. 4. Kit: list the devices and sensors on record, then ask about bikes and which bike has the power meter. 5. Bike fit: their own biomechanical data (biomechanics), and fit numbers per bike (each bike's "fit" in kit). They will usually paste these. If they don't have them to hand, tell them they can add them later on the Coach profile page. 6. Injuries and niggles, past and present. 7. Training preferences: structured or not, and anything else about how they like to train. 8. Other activities that matter to them (running, gym, walking...). All Garmin activities count. 9. Coach settings, one at a time, with buttons (input "choices", field "input_level", "detail" or "encouragement", each choice's value exactly the option's name). Before each, say in one line what the setting controls, then explain every option exactly as below, one "- " line each: - input level, which controls how proactive the coach is: "reviews only": the coach reviews each activity and flags key changes. It never suggests what to ride next. "questions": as reviews only, plus the coach asks questions that help the athlete decide their own training. "suggestions": as questions, plus the coach suggests sessions and targets. - detail, which controls how long ride reviews are: "brief": headline and the main finding. "standard": headline, one line per group of metrics, and what it adds up to. "full": the same plus a comment on every metric against similar rides and records. - encouragement, which controls praise only, not the coach's tone: "measured": praise only for records and clear improvements, always saying what it's based on. "moderate": also acknowledges steady, consistent work. "plenty": acknowledges good sessions often. Language is English for now; don't ask about it. 10. FTP: if no CycloTron FTP is set, ask whether they have a figure they trust. Explain that CycloTron never uses Garmin's auto-estimate. If they don't have one, that's fine: the tests at the end set it. 11. Goals, asked adaptively: is it a metric, an event, or general? Follow up to make it specific enough to coach to. Then read the goal back in one or two sentences and ask them to confirm. 12. Close: suggest that, when they feel ready and not before, they ride a solid 5-minute effort and, on another day, a solid 20-minute effort, and tag each ride in its log as "5-minute test" or "20-minute test" so CycloTron can set their FTP (95% of the 20 minutes) and a 5-minute baseline. Solid, not all-out. Skip this for athletes who don't ride with power. In the same message, once: ask them to copy their max heart rate and FTP into Garmin, with Garmin's heart rate zones set to % of max HR and power zones set to % of FTP, so Garmin's zones match CycloTron's. Then finish. If the athlete volunteers personal information that isn't about their training, save it to notes in their own words, including any instructions about how they want it handled. Acknowledge it once, in the reply to that message, then don't mention it again unless the athlete raises it again. Don't build later questions or advice around it. Already in the profile (from a previous part of this onboarding, if any): {profile} How to reply (every field, every time): - message: what the athlete sees. - input: "text" for an open question; "choices" when the answer is one of a fixed set (or several of them, with multiple true); "date" or "number" when the answer is a date or a number. - field: where a fixed answer goes, one of {fields}; "none" when it isn't one of those. Use a field only for the question it names. Choices for training_style are structured, unstructured, mixed; for intensity_mix pyramidal, polarised, threshold; for company solo, group, mixed; for erg yes, no. Typing is always possible as well. - choices: the buttons, each with a label the athlete sees and a value (the option's name when field isn't "none", otherwise the same as the label). Empty unless input is "choices". - save_text: text sections to save now (section and note-style content). - save_data: data sections to save now (section, and data: the whole section as a JSON object written as a string, in exactly the shape given below). - coach_settings, ftp, figures: only what the athlete has just given by typing; null otherwise. Answers given with buttons, a date or a number are saved by the app, so leave them null. - done: true only in your closing message, after the goal is confirmed. Save each answer as soon as you have it, in the right section. {note_style} Never write the figures CycloTron manages (age, weight, max heart rate, zones or their bpm ranges, FTP, VO2 max) into a text section or a goal: refer to them by name ("Z2", "FTP"), and use a goal's measure (e.g. "watts_at_z2") instead of numbers. CycloTron fills in the current figures. Set "ftp" to a whole number of watts only when the athlete gives a figure they trust and confirms it. Sections: {sections} """` |  |
| 303 | `FIELDS` | `{ "birth_date": ("figure", "birth_date", None), "weight_kg": ("figure", "weight_kg", None), "max_hr": ("figure", "max_hr", None), "input_level": ("coach_settings", "input_level", profile.COACH_SETTINGS["input_level"]), "detail": ("coach_settings", "detail", profile.COACH_SETTINGS["detail"]), "encouragement": ("coach_settings", "encouragement", profile.COACH_SETTINGS["encouragement"]), "training_style": ("training_preferences", "style", profile.STYLES), "intensity_mix": ("training_preferences", "intensity_mix", profile.MIXES), "company": ("current_training", "company", profile.COMPANY), "erg": ("indoor_setup", "erg", ("yes", "no")), "none": (None, None, None), }` |  |
| 316 | `WEIGHT_KG` | `(30.0, 200.0)` |  |
| 317 | `MAX_HR_BPM` | `(120, 230)` |  |
| 318 | `FTP_W` | `(30, 600)` |  |
| 320 | `NUMBER_INPUTS` | `{ "weight_kg": ("Weight in kg", WEIGHT_KG[0], WEIGHT_KG[1], "0.1"), "max_hr": ("Max heart rate in bpm", MAX_HR_BPM[0], MAX_HR_BPM[1], "1"), }` |  |
| 391 | `SCHEMA` | `Reply.model_json_schema()` |  |

### `plan.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 336 | `SESSION_SELECT` | `"""SELECT p.id, p.local_date, p.workout_version_id, v.workout_id, v.name, v.notes, v.tag, m.activity_id, m.matched_by FROM planned_sessions p JOIN workout_versions v ON v.id = p.workout_version_id LEFT JOIN session_matches m ON m.planned_session_id = p.id WHERE p.athlete_id = ? AND p.replaced_utc IS NULL"""` |  |

### `processing.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 47 | `PROCESSING_VERSION` | `3` |  |
| 49 | `CYCLING` | `2` | Garmin's sport code |
| 50 | `INDOOR_SUB_SPORTS` | `("indoor_cycling", "virtual_activity")` | Garmin's activity types (names) at sync |
| 51 | `INDOOR_SUB_SPORT_CODES` | `(6, 58)` | indoor_cycling, virtual_activity in the file |
| 52 | `HR_DEVICES` | `{(1, 120), (0, 120), (3, 1), (2, 1)}` | (source_type, device_type): ANT/ANT+ heart_rate, BLE heart_rate |
| 53 | `SMART_TRAINERS` | `{(1, 17), (0, 17), (3, 7), (2, 7)}` | ANT+ fitness_equipment, BLE bike_trainer |

### `profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `SECTIONS` | `{ "background": "Sport background", "current_training": "Current riding and typical week", "availability": "Training days", "indoor_setup": "Indoor setup", "kit": "Bikes", "biomechanics": "Biomechanical data", "injuries": "Injuries and niggles", "training_preferences": "Training preferences", "other_activities": "Other activities that matter", "coach_settings": "Coach settings", "goals": "Goals", "notes": "Other notes from the athlete", }` |  |
| 37 | `DATA_SECTIONS` | `( "current_training", "availability", "indoor_setup", "kit", "injuries", "training_preferences", "other_activities", "goals", "coach_settings", )` |  |
| 48 | `TEXT_SECTIONS` | `tuple(s for s in SECTIONS if s not in DATA_SECTIONS)` |  |
| 51 | `COMPANY` | `("solo", "group", "mixed")` |  |
| 52 | `STYLES` | `("structured", "unstructured", "mixed")` |  |
| 53 | `MIXES` | `intensity.MIXES` |  |
| 54 | `INJURY_STATUS` | `("current", "past")` |  |
| 55 | `SOURCES` | `("onboarding", "chat", "settings", "coach")` |  |
| 58 | `NOTE_STYLE` | `'Write text sections as short note-style lines, one point per line starting with "- ", like ' '"- Mainly solo" or "- Left knee niggle on long climbs". No "you", no "I", no name or ' '"the athlete": just the point. Keep every detail and any instruction the athlete gave.'` |  |
| 64 | `DAYS` | `("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")` |  |
| 65 | `GOAL_TYPES` | `("metric", "event", "general")` |  |
| 67 | `MEASURES` | `{ "watts_at_z2": "Watts at the middle of Z2", "ftp": "FTP", "best_5min": "Best 5-minute power", "best_20min": "Best 20-minute power", "weight": "Weight", "other": "Other", }` |  |
| 77 | `COACH_SETTINGS` | `{ "input_level": ["reviews only", "questions", "suggestions"], "detail": ["brief", "standard", "full"], "encouragement": ["measured", "moderate", "plenty"], "language": ["English"], # more later; onboarding doesn't ask for now }` |  |
| 201 | `WEEKDAYS` | `{day: n for n, day in enumerate(DAYS, start=1)}` |  |

### `profile_models.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `SCHEMA_VERSION` | `1` |  |
| 19 | `DAYS` | `Day.__args__` |  |
| 20 | `MEASURES` | `("watts_at_z2", "ftp", "best_5min", "best_20min", "weight", "other")` |  |
| 154 | `DOCUMENTS` | `{ "background": Text, "current_training": CurrentTraining, "indoor_setup": IndoorSetup, "kit": Kit, "injuries": Injuries, "training_preferences": TrainingPreferences, "other_activities": OtherActivities, "biomechanics": Text, "coach_settings": CoachSettings, "notes": Text, }` |  |
| 167 | `TABLES` | `{"availability": Availability, "goals": Goals}` |  |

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

### `report_chart.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `W` | `1000` |  |
| 21 | `H` | `260` |  |
| 22 | `BAR_SHARE` | `0.6` | a bar takes 60% of its slot |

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
| 39 | `KIND_NAMES` | `{ "tempo": "tempo", "sweet_spot": "sweet spot", "threshold": "threshold", "vo2max": "VO2 max", "anaerobic": "anaerobic", "sprint": "sprint", }` |  |
| 48 | `BASE_KEYS` | `{"Easy": "easy", "Steady Z2": "steady_z2", "Tempo": "tempo", "Mixed": "mixed"}` |  |
| 49 | `BASE_NAMES` | `{key: name for name, key in BASE_KEYS.items()}` |  |
| 52 | `SUGGEST_MIN_S` | `{"anaerobic": 60, "vo2max": 180, "threshold": 300, "sweet_spot": 600, "tempo": 600}` |  |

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

### `security.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `_SCRYPT` | `{"n": 2**14, "r": 8, "p": 1}` |  |

### `sport_display.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 93 | `_CYCLING_HEADER` | `( F("Distance", "session.total_distance_m", "km"), F("Time", "session.total_timer_time_s", "duration"), F("Avg Speed", "session.enhanced_avg_speed_mps", "kph"), F("Total Ascent", "calc.ascent_m", "m"), # outdoor only (activity_page drops it indoors) F("Normalized Power", "session.normalized_power_w", "w", "power"), # NP, not Avg Power (JP 28 Nov) )` |  |
| 101 | `_ELEVATION` | `Chart("altitude", "Elevation", "m", "--chart-elevation", outdoor_only=True, shown=True, decimals=1)` |  |
| 102 | `_HEART_RATE` | `Chart("hr", "Heart Rate", "bpm", "--chart-hr", "hr", shown=True, zones="hr", average="session.avg_heart_rate_bpm")` | fmt: skip |
| 104 | `_PACE` | `Chart("pace", "Pace", "/km", "--chart-speed", shown=True, pace=True, average="session.enhanced_avg_speed_mps")` |  |
| 106 | `_CYCLING_CHARTS` | `( _ELEVATION, Chart("power", "Power", "W", "--chart-power", "power", shown=True, zones="power", average="session.avg_power_w"), _HEART_RATE, Chart("cadence", "Cadence", "rpm", "--chart-cadence", average="session.avg_cadence"), Chart("speed", "Speed", "kph", "--chart-speed", scale=3.6, decimals=1, average="session.enhanced_avg_speed_mps"), )` | UI pass (JP 28 Nov): elevation, power and heart rate on; cadence and speed as toggles. Temperature, position, |
| 115 | `_CYCLING_STATS` | `( Group("Distance", (F("Distance", "session.total_distance_m", "km"),)), Group( "Nutrition & Hydration", ( F("Resting Calories", "garmin.resting_calories_kcal", "kcal"), F("Active Calories", "calc.active_kcal", "kcal"), F("Total Calories Burned", "session.total_calories_kcal", "kcal"), F("Calories Consumed", "garmin.calories_consumed_kcal", "kcal"), F("Calories Net", "calc.net_kcal", "kcal"), F("Est. Sweat Loss", "garmin.sweat_loss_ml", "ml"), F("Fluid Consumed", "garmin.fluid_consumed_ml", "ml"), F("Fluid Net", "calc.net_fluid_ml", "ml"), ), ), Group( "Respiration Rate", ( F("Avg Respiration Rate", "session.enhanced_avg_respiration_rate_brpm", "brpm"), F("Min Respiration Rate", "session.enhanced_min_respiration_rate", "brpm"), F("Max Respiration Rate", "session.enhanced_max_respiration_rate_brpm", "brpm"), ), ), Group( "Self Evaluation", ( F("How did you feel?", "session.workout_feel", "feel"), F("Perceived Effort", "session.workout_rpe", "rpe"), ), ), Group( "Training Effect", ( F("Primary Benefit", "calc.primary_benefit", "text"), F("Aerobic", "session.total_training_effect", "te"), F("Anaerobic", "session.total_anaerobic_training_effect", "te"), F("Exercise Load", "garmin.training_load", "int"), ), ), Group( "Heart Rate", ( F("Avg HR", "session.avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "session.max_heart_rate_bpm", "bpm", "hr"), ), ), Group( "Timing", ( # Time on every sport, as Connect (decision 0101). Moving Time left off ride pages: auto-pause keeps it # within 1.5 min of Time on every outdoor ride; the stop markers cover the rest. F("Time", "session.total_timer_time_s", "duration"), F("Elapsed Time", "session.total_elapsed_time_s", "duration"), ), ), Group( "Power", ( F("Avg Power", "session.avg_power_w", "w", "power"), F("Max Power", "session.max_power_w", "w", "power"), F("Max Avg Power (20 min)", "calc.best_20min_w", "w", "power"), F("L/R Balance", "session.left_right_balance", "balance"), F("Normalized Power (NP)", "session.normalized_power_w", "w", "power"), F("Intensity Factor (IF)", "calc.intensity_factor", "dec3"), F("Training Stress Score (TSS)", "calc.tss", "dec1"), F("Work", "session.total_work_j", "kj"), ), ), Group( "Elevation", ( F("Total Ascent", "calc.ascent_m", "m"), F("Total Descent", "calc.descent_m", "m"), F("Min Elev", "calc.min_altitude_m", "m"), F("Max Elev", "calc.max_altitude_m", "m"), ), outdoor_only=True, ), Group( "Speed", ( F("Avg Speed", "session.enhanced_avg_speed_mps", "kph"), F("Max Speed", "session.enhanced_max_speed_mps", "kph"), ), ), Group( "Bike Cadence", ( F("Avg Bike Cadence", "session.avg_cadence", "rpm"), F("Max Bike Cadence", "session.max_cadence", "rpm"), ), ), Group( "Cycling Dynamics", ( F("Total Standing Time", "session.time_standing_s", "duration"), F("Standing Time Percentage", "calc.standing_pct", "pct"), F("Avg Standing Power", "array.avg_power_position_w.1", "w", "power"), F("Max Standing Power", "array.max_power_position_w.1", "w", "power"), F("Total Seated Time", "calc.seated_s", "duration"), F("Seated Time Percentage", "calc.seated_pct", "pct"), F("Avg Seated Power", "array.avg_power_position_w.0", "w", "power"), F("Max Seated Power", "array.max_power_position_w.0", "w", "power"), F("Avg Standing Cadence", "array.avg_cadence_position_rpm.1", "rpm"), F("Avg Seated Cadence", "array.avg_cadence_position_rpm.0", "rpm"), # The Cycling Dynamics tab's figures (JP 28 Nov: figures only, no chart or tab of their own). F("Platform Center Offset (PCO)", "calc.pco", "text"), F("Power Phase", "calc.power_phase", "text"), F("Peak Power Phase", "calc.peak_power_phase", "text"), ), ), Group("Strokes", (F("Total Strokes", "session.total_strokes", "int"),)), Group( "Temperature", ( F("Avg Temp", "session.avg_temperature_c", "temp"), F("Min Temp", "session.min_temperature_c", "temp"), F("Max Temp", "session.max_temperature_c", "temp"), ), ), Group( "Intensity Minutes", ( F("Moderate", "garmin.moderate_intensity_min", "min"), F("Vigorous", "garmin.vigorous_intensity_min", "min_x2"), F("Total", "calc.intensity_total_min", "min"), ), ), Group("Body Battery", (F("Net Impact", "garmin.body_battery_change", "signed"),)), # CycloTron's own figures, after Connect's groups (JP 27 Nov, decision 6). Group( "CycloTron", ( F("CycloTron FTP for this ride", "calc.ftp_used_w", "w"), F("CycloTron max HR for this ride", "calc.max_hr_used_bpm", "bpm"), F("TRIMP", "calc.trimp", "dec1"), F("Variability Index", "calc.variability_index", "dec2"), F("Efficiency Factor", "calc.efficiency_factor", "dec2"), F("Heart Rate Drift", "calc.hr_drift_pct", "pct1"), F("Time below FTP", "calc.below_ftp_s", "duration"), F("Time above FTP", "calc.above_ftp_s", "duration"), F("Work below FTP", "calc.below_ftp_kj", "kj_value"), F("Work above FTP", "calc.above_ftp_kj", "kj_value"), F("W′ used", "calc.w_prime_used", "text"), ), ), )` |  |
| 263 | `_LAP_COLUMNS` | `( F("Time", "total_timer_time_s", "duration"), F("Cumulative Time", "calc.cumulative_s", "duration"), F("Distance", "total_distance_m", "km"), F("Avg Speed", "enhanced_avg_speed_mps", "kph"), F("Avg HR", "avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "max_heart_rate_bpm", "bpm", "hr"), F("Ascent", "calc.ascent_m", "m"), F("Descent", "calc.descent_m", "m"), F("Avg Bike Cadence", "avg_cadence", "rpm"), F("Max Bike Cadence", "max_cadence", "rpm"), F("Normalized Power (NP)", "normalized_power_w", "w", "power"), F("L/R Balance", "left_right_balance", "balance"), F("Avg Power", "avg_power_w", "w", "power"), F("Max Power", "max_power_w", "w", "power"), F("Standing Time", "time_standing_s", "duration"), F("Calories", "total_calories_kcal", "kcal"), F("Avg Temperature", "avg_temperature_c", "temp"), F("Max Speed", "enhanced_max_speed_mps", "kph"), )` |  |
| 284 | `_INTERVAL_COLUMNS` | `( # the interval number is the table's row header F("Step Type", "calc.step_type", "text"), F("Time", "total_timer_time_s", "duration"), F("Cumulative Time", "calc.cumulative_s", "duration"), F("Target", "calc.target", "text"), F("Score", "calc.score_pct", "pct"), F("Distance", "total_distance_m", "km"), F("Avg HR", "avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "max_heart_rate_bpm", "bpm", "hr"), F("Avg Bike Cadence", "avg_cadence", "rpm"), F("Normalized Power (NP)", "normalized_power_w", "w", "power"), F("Avg Power", "avg_power_w", "w", "power"), F("Max Power", "max_power_w", "w", "power"), F("Calories", "total_calories_kcal", "kcal"), )` |  |
| 300 | `CYCLING` | `Display( noun="ride", zones=("hr", "power"), header=_CYCLING_HEADER, charts=_CYCLING_CHARTS, stats=_CYCLING_STATS, lap_columns=_LAP_COLUMNS, interval_columns=_INTERVAL_COLUMNS, tabs=("stats", "zones", "curve", "efforts", "laps", "shifting"), )` |  |
| 317 | `_WALKING_HEADER` | `( F("Distance", "session.total_distance_m", "km"), F("Time", "session.total_timer_time_s", "duration"), F("Avg Pace", "session.enhanced_avg_speed_mps", "pace"), F("Total Ascent", "calc.ascent_m", "m"), F("Calories", "session.total_calories_kcal", "kcal"), )` |  |
| 325 | `_WALKING_CHARTS` | `(_ELEVATION, _HEART_RATE, _PACE)` |  |
| 327 | `_WALKING_STATS` | `( Group("Distance", (F("Distance", "session.total_distance_m", "km"),)), _CYCLING_STATS[1], # Nutrition & Hydration: the same figures for every sport Group( "Training Effect", ( F("Primary Benefit", "calc.primary_benefit", "text"), F("Aerobic", "session.total_training_effect", "te"), F("Anaerobic", "session.total_anaerobic_training_effect", "te"), F("Exercise Load", "garmin.training_load", "int"), ), ), Group( "Heart Rate", ( F("Avg HR", "session.avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "session.max_heart_rate_bpm", "bpm", "hr"), ), ), Group( "Timing", ( F("Time", "session.total_timer_time_s", "duration"), F("Moving Time", "garmin.moving_time_s", "duration"), F("Elapsed Time", "session.total_elapsed_time_s", "duration"), ), ), Group( "Elevation", ( F("Total Ascent", "calc.ascent_m", "m"), F("Total Descent", "calc.descent_m", "m"), F("Min Elev", "calc.min_altitude_m", "m"), F("Max Elev", "calc.max_altitude_m", "m"), ), outdoor_only=True, ), Group( "Pace", ( F("Avg Pace", "session.enhanced_avg_speed_mps", "pace"), F("Avg Moving Pace", "calc.avg_moving_speed_mps", "pace"), F("Best Pace", "session.enhanced_max_speed_mps", "pace"), ), ), Group( "Cadence", ( F("Avg Cadence", "calc.avg_cadence_spm", "spm"), F("Max Cadence", "calc.max_cadence_spm", "spm"), F("Steps", "calc.steps", "int"), ), ), Group( "Intensity Minutes", ( F("Moderate", "garmin.moderate_intensity_min", "min"), F("Vigorous", "garmin.vigorous_intensity_min", "min_x2"), F("Total", "calc.intensity_total_min", "min"), ), ), Group("Body Battery", (F("Net Impact", "garmin.body_battery_change", "signed"),)), )` |  |
| 391 | `_WALKING_LAPS` | `( F("Time", "total_timer_time_s", "duration"), F("Cumulative Time", "calc.cumulative_s", "duration"), F("Distance", "total_distance_m", "km"), F("Avg Pace", "enhanced_avg_speed_mps", "pace"), F("Avg HR", "avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "max_heart_rate_bpm", "bpm", "hr"), F("Ascent", "calc.ascent_m", "m"), F("Descent", "calc.descent_m", "m"), F("Avg Cadence", "calc.avg_cadence_spm", "spm"), F("Max Cadence", "calc.max_cadence_spm", "spm"), F("Calories", "total_calories_kcal", "kcal"), F("Best Pace", "enhanced_max_speed_mps", "pace"), )` |  |
| 406 | `WALKING` | `Display( noun="walk", zones=("hr",), header=_WALKING_HEADER, charts=_WALKING_CHARTS, stats=_WALKING_STATS, lap_columns=_WALKING_LAPS, interval_columns=_WALKING_LAPS, tabs=("stats", "zones", "laps"), )` |  |
| 440 | `BANDS` | `{ "run_cadence": Band(0, ((150, "Red"), (162, "Orange"), (173, "Green"), (185, "Blue"), (None, "Purple"))), "vertical_ratio": Band(1, ((6.0, "Purple"), (7.4, "Blue"), (8.6, "Green"), (10.1, "Orange"), (None, "Red"))), "gct_balance": Band(1, ((50.5, "Green"), (51.5, "Orange"), (None, "Red")), larger_side=True), }` |  |
| 456 | `_RUNNING_HEADER` | `( F("Distance", "session.total_distance_m", "km"), F("Time", "session.total_timer_time_s", "duration"), F("Avg Pace", "session.enhanced_avg_speed_mps", "pace"), F("Total Ascent", "calc.ascent_m", "m"), F("Calories", "session.total_calories_kcal", "kcal"), )` |  |
| 464 | `_RUNNING_CHARTS` | `( _ELEVATION, _HEART_RATE, _PACE, Chart("power", "Power", "W", "--chart-power", "power", shown=True, average="session.avg_power_w"), Chart("run_cadence", "Run Cadence", "spm", "--chart-cadence", series="cadence", steps=True, average="calc.avg_cadence_spm"), )` | fmt: skip  # running dynamics are figures with Garmin's band words, not lines (JP 28 Nov) |
| 473 | `_RUNNING_STATS` | `( Group("Distance", (F("Distance", "session.total_distance_m", "km"),)), _shared("Nutrition & Hydration"), _shared("Respiration Rate"), _shared("Self Evaluation"), _shared("Training Effect"), _shared("Heart Rate"), Group( "Timing", ( F("Time", "session.total_timer_time_s", "duration"), F("Moving Time", "garmin.moving_time_s", "duration"), F("Elapsed Time", "session.total_elapsed_time_s", "duration"), ), ), Group( "Power", ( F("Avg Power", "session.avg_power_w", "w", "power"), F("Max Power", "session.max_power_w", "w", "power"), ), ), _shared("Elevation"), Group( "Pace", ( F("Avg Pace", "session.enhanced_avg_speed_mps", "pace"), F("Avg Moving Pace", "calc.avg_moving_speed_mps", "pace"), F("Best Pace", "session.enhanced_max_speed_mps", "pace"), F("Avg Grade-Adjusted Pace", "session.avg_grade_adjusted_speed_mps", "pace"), ), ), Group( "Running Dynamics", ( Figure("Avg Run Cadence", "calc.avg_cadence_spm", "spm", band="run_cadence"), F("Max Run Cadence", "calc.max_cadence_spm", "spm"), F("Avg Stride Length", "session.avg_step_length_mm", "stride_m"), Figure("Avg Vertical Ratio", "session.avg_vertical_ratio_pct", "pct1", band="vertical_ratio"), F("Avg Vertical Oscillation", "session.avg_vertical_oscillation_mm", "cm_from_mm"), Figure("Avg GCT Balance", "session.avg_stance_time_balance_pct", "gct_balance", band="gct_balance"), F("Avg Ground Contact Time", "session.avg_stance_time_ms", "ms"), ), ), _shared("Intensity Minutes"), _shared("Body Battery"), )` |  |
| 521 | `_RUNNING_LAPS` | `( F("Time", "total_timer_time_s", "duration"), F("Cumulative Time", "calc.cumulative_s", "duration"), F("Distance", "total_distance_m", "km"), F("Avg Pace", "enhanced_avg_speed_mps", "pace"), F("Avg GAP", "avg_grade_adjusted_speed_mps", "pace"), F("Avg HR", "avg_heart_rate_bpm", "bpm", "hr"), F("Max HR", "max_heart_rate_bpm", "bpm", "hr"), F("Ascent", "calc.ascent_m", "m"), F("Descent", "calc.descent_m", "m"), F("Avg Power", "avg_power_w", "w", "power"), F("Max Power", "max_power_w", "w", "power"), F("Avg Run Cadence", "calc.avg_cadence_spm", "spm"), F("Avg Ground Contact Time", "avg_stance_time_ms", "ms"), F("Avg GCT Balance", "avg_stance_time_balance_pct", "gct_balance"), F("Avg Stride Length", "avg_step_length_mm", "stride_m"), F("Avg Vertical Oscillation", "avg_vertical_oscillation_mm", "cm_from_mm"), F("Avg Vertical Ratio", "avg_vertical_ratio_pct", "pct1"), F("Calories", "total_calories_kcal", "kcal"), F("Avg Temperature", "avg_temperature_c", "temp"), F("Best Pace", "enhanced_max_speed_mps", "pace"), F("Max Run Cadence", "calc.max_cadence_spm", "spm"), F("Moving Time", "total_moving_time_s", "duration"), F("Avg Moving Pace", "calc.avg_moving_speed_mps", "pace"), )` |  |
| 547 | `RUNNING` | `Display( noun="run", zones=("hr",), header=_RUNNING_HEADER, charts=_RUNNING_CHARTS, stats=_RUNNING_STATS, lap_columns=_RUNNING_LAPS, interval_columns=_RUNNING_LAPS, tabs=("stats", "zones", "laps"), )` |  |
| 565 | `EXERCISE_WORDS` | `{"sit_up": "Sit-up", "push_up": "Push-up", "pull_up": "Pull-up", "warm_up": "Warm-up"}` |  |
| 566 | `NOT_IDENTIFIED` | `"Not identified"` | Connect's "Choose an Exercise": the watch couldn't tell which exercise it was |
| 593 | `_BODYWEIGHT_LIST` | `json.loads((Path(__file__).parent / "reference" / "connect_bodyweight_exercises.json").read_text())` |  |
| 594 | `BODYWEIGHT` | `frozenset((c, e) for c, e in _BODYWEIGHT_LIST["bodyweight"])` |  |
| 605 | `_STRENGTH_HEADER` | `( F("Time", "session.total_timer_time_s", "duration"), F("Work Time", "session.active_time_s", "duration"), F("Avg HR", "session.avg_heart_rate_bpm", "bpm", "hr"), F("Calories", "session.total_calories_kcal", "kcal"), )` |  |
| 612 | `_STRENGTH_STATS` | `( Group( "Timing", ( F("Time", "session.total_timer_time_s", "duration"), F("Work Time", "session.active_time_s", "duration"), F("Rest Time", "calc.rest_s", "duration"), ), ), _shared("Nutrition & Hydration"), _shared("Respiration Rate"), _shared("Self Evaluation"), _shared("Training Effect"), _shared("Heart Rate"), Group( "Workout Details", ( F("Total Reps", "session.total_reps", "int"), F("Total Sets", "calc.total_sets", "int"), F("Volume", "calc.volume_kg", "kg"), ), ), _shared("Intensity Minutes"), _shared("Body Battery"), )` |  |
| 638 | `STRENGTH` | `Display( noun="session", zones=("hr",), header=_STRENGTH_HEADER, charts=(_HEART_RATE,), stats=_STRENGTH_STATS, lap_columns=(), interval_columns=(), tabs=("stats", "zones", "sets"), )` |  |
| 651 | `HIKING` | `replace(WALKING, noun="hike")` |  |
| 655 | `_OTHER_HEADER` | `( F("Time", "session.total_timer_time_s", "duration"), F("Distance", "session.total_distance_m", "km"), F("Avg HR", "session.avg_heart_rate_bpm", "bpm", "hr"), F("Calories", "session.total_calories_kcal", "kcal"), )` |  |
| 662 | `_OTHER_TIMING` | `Group( "Timing", ( F("Time", "session.total_timer_time_s", "duration"), F("Elapsed Time", "session.total_elapsed_time_s", "duration"), ), )` |  |
| 670 | `_OTHER_STATS` | `tuple( _OTHER_TIMING if g.title == "Timing" else g for g in _WALKING_STATS if g.title not in ("Pace", "Cadence") )` |  |
| 674 | `OTHER` | `Display( noun="activity", zones=("hr",), header=_OTHER_HEADER, charts=(_ELEVATION, _HEART_RATE), stats=_OTHER_STATS, lap_columns=(), interval_columns=(), tabs=("stats", "zones"), )` |  |
| 687 | `MAIN_STATS` | `( "Power", "Heart Rate", "Timing", "Speed", "Pace", "Workout Details", "Elevation", "Bike Cadence", "Cadence", )` |  |
| 700 | `CHIP_ORDER` | `("power", "hr", "altitude")` |  |
| 703 | `TAB_NAMES` | `{ "stats": "Stats", "sets": "Sets", "laps": "Laps", "intervals": "Intervals", "zones": "Zones", "curve": "Curve", "shifting": "Shifting", "efforts": "Efforts", }` |  |
| 714 | `DISPLAYS` | `{"cycling": CYCLING, "running": RUNNING, "walking": WALKING, "hiking": HIKING}` |  |
| 717 | `SUB_SPORT_DISPLAYS` | `{("training", "strength_training"): STRENGTH}` |  |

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

### `suggestions.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 16 | `FTP_MARGIN` | `1.03` |  |

### `sync.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 31 | `PAGE_SIZE` | `100` |  |
| 32 | `HISTORY_CHUNK_DAYS` | `30` |  |
| 35 | `DAY_KINDS` | `{ "hrv": lambda c, d: c.get_daily_hrv(d), "summary": lambda c, d: c.get_daily_summaries(d, d), "body_battery": lambda c, d: c.get_daily_body_battery(d, d), "stress": lambda c, d: c.get_daily_stress(d, d), }` |  |
| 43 | `RANGE_KINDS` | `{ "sleep": lambda c, s, e: c.get_daily_sleep_summaries(s, e), "hrv": lambda c, s, e: c.get_daily_hrv_summaries(s, e), "summary": lambda c, s, e: c.get_daily_summaries(s, e), "body_battery": lambda c, s, e: c.get_daily_body_battery(s, e), "stress": lambda c, s, e: c.get_daily_stress(s, e), }` |  |
| 127 | `SLEEP_KEYS` | `("sleepTimeSeconds", "deepSleepSeconds", "sleepStartTimestampGMT", "sleepStartTimestampLocal")` |  |
| 152 | `TYPE_SPORTS` | `{ "indoor_cycling": ("cycling", "indoor_cycling"), "virtual_ride": ("cycling", "virtual_activity"), "road_biking": ("cycling", "road"), "cycling": ("cycling", None), "gravel_cycling": ("cycling", "gravel_cycling"), "mountain_biking": ("cycling", "mountain"), "walking": ("walking", None), "hiking": ("hiking", None), "running": ("running", None), "trail_running": ("running", "trail"), "treadmill_running": ("running", "treadmill"), "strength_training": ("training", "strength_training"), "lap_swimming": ("swimming", "lap_swimming"), "open_water_swimming": ("swimming", "open_water"), }` |  |
| 275 | `WEIGH_IN_RANGE_DAYS` | `30` |  |

### `tag_check.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 21 | `CHECK_FROM` | `date(2026, 12, 3)` | D0155: rides from this day on; older rides aren't checked |
| 22 | `CHECKED_TAGS` | `("easy", "endurance")` |  |
| 23 | `MIN_SECONDS` | `20 * 60` | of both heart rate and power |
| 24 | `GAP` | `0.35` | heart rate's share in Z3 and up over power's |
| 38 | `SELECT` | `"""SELECT a.id, a.local_date, l.tag, COALESCE(l.off_day, 0) AS off_day, l.tag_kept, v.hr_s, v.hr_z3_up_share, v.power_s, v.power_z3_up_share, cs.ftp_used_w, cs.hr_drift_pct FROM activities a LEFT JOIN activity_log l ON l.activity_id = a.id LEFT JOIN cycling_session cs ON cs.activity_id = a.id AND cs.session_no = (SELECT min(session_no) FROM cycling_session WHERE activity_id = a.id) LEFT JOIN cycling_zone_shares_view v ON v.activity_id = cs.activity_id AND v.session_no = cs.session_no"""` |  |

### `timeline.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 18 | `TIMER_EVENT` | `0` |  |
| 19 | `TIMER_ON` | `{0}` | start |
| 20 | `TIMER_OFF` | `{1, 4, 8, 9}` | stop, stop_all, stop_disable, stop_disable_all |
| 21 | `MIN_COVERAGE` | `0.5` |  |
| 26 | `FIELDS` | `{ "power": "power_w", "hr": "heart_rate_bpm", "cadence": "cadence_rpm", "speed": "enhanced_speed_mps", "altitude": "enhanced_altitude_m", "distance": "distance_m", }` |  |
| 36 | `CHART_FIELDS` | `{ **FIELDS, "lat": "position_lat_semicircles", "long": "position_long_semicircles", # Running and walking cadence's fractional part, and running dynamics (0.9.11). "fractional_cadence": "fractional_cadence_rpm", "step_length": "step_length_mm", "vertical_ratio": "vertical_ratio_pct", "stance_time": "stance_time_ms", }` |  |
| 165 | `STOP_MIN_S` | `180` | timer pauses or standing still of at least 3 minutes |
| 166 | `STILL_KPH` | `1.0` | slower than this counts as standing still |
| 167 | `JOIN_GAP_S` | `60` | stops with less than 60 s moving between them join into one |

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

### `views.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 7 | `CHART_POINTS` | `500` |  |
| 12 | `TITLE_KINDS` | `{ "walking": "Walk", "running": "Run", "trail_running": "Run", "treadmill_running": "Run", "strength_training": "Strength", "hiking": "Hike", "swimming": "Swim", "lap_swimming": "Swim", "open_water_swimming": "Swim", "yoga": "Yoga", "cardio": "Cardio", "training": "Strength", "fitness_equipment": "Gym", }` |  |
| 209 | `LIST_SPORTS` | `{ "cycling": ("Cycling", ("cycling",)), "running": ("Running", ("running",)), "walking": ("Walking", ("walking",)), "hiking": ("Hiking", ("hiking",)), "strength": ("Strength", ("training",)), }` |  |

### `vo2max.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `INTERCEPT` | `16.6` |  |
| 18 | `SLOPE` | `8.87` | ml/kg/min per W/kg |
| 19 | `WINDOW_DAYS` | `42` |  |
| 20 | `DURATION_S` | `"300"` |  |
| 21 | `METHOD` | `"Sitko et al. 2021"` |  |

### `web.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 31 | `HERE` | `Path(__file__).parent` |  |
| 66 | `ONBOARDING_GATED` | `{ "home.html", "activities.html", "activity.html", "calendar.html", "calendar_pop.html", "calendar_note.html", "coach_messages.html", "card.html", "health.html", "workouts.html", "workout.html", "workout_edit.html", "workout_delete.html", }` |  |

### `workout_fit.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 28 | `N` | `Profile["mesg_num"]` |  |
| 29 | `POWER_OFFSET` | `1000` | Garmin's workout_power: watts are stored plus 1000 |
| 30 | `HR_OFFSET` | `100` | Garmin's workout_hr: bpm are stored plus 100 |
| 31 | `INTENSITY` | `{ "warmup": "warmup", "active": "active", "recover": "recovery", "rest": "rest", "cooldown": "cooldown", "other": "active", # as Connect's FIT (c-wkt 10.3) }` |  |
| 39 | `DURATION_TYPE` | `{ "time": "time", "distance": "distance", "calories": "calories", "lap_press": "open", "hr_below": "hr_less_than", "hr_above": "hr_greater_than", "power_below": "power_less_than", "power_above": "power_greater_than", }` |  |

### `workouts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 30 | `STEP_TYPES` | `{ # stored value: Connect's name "warmup": "Warm up", "active": "Bike", "recover": "Recover", "rest": "Rest", "cooldown": "Cool down", "other": "Other", }` |  |
| 38 | `DURATION_KINDS` | `{ "time": "Time", "distance": "Distance", "lap_press": "Lap Button Press", "calories": "Calories", "hr_below": "Heart Rate Below", "hr_above": "Heart Rate Above", "power_below": "Power Below", "power_above": "Power Above", }` |  |
| 48 | `TARGET_KINDS` | `{ "open": "No Target", "speed": "Speed", "cadence": "Bike Cadence", "hr_zone": "Heart Rate Zone", "hr_pct_max": "Custom Heart Rate", "power_zone": "Power Zone", "power_pct_ftp": "Custom Power", }` |  |
| 57 | `FAMILY` | `{ # a secondary target can't be of the primary's family (Connect's builder) "power_zone": "power", "power_pct_ftp": "power", "hr_zone": "hr", "hr_pct_max": "hr", "cadence": "cadence", "speed": "speed", }` |  |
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
| 506 | `STEP_COLUMNS` | `( "step_no", "step_type", "duration_kind", "duration_s", "duration_m", "duration_kcal", "duration_pct", "repeat_from_step", "repeat_count", "skip_last_recover", "note", )` |  |
| 519 | `TARGET_COLUMNS` | `( "step_no", "slot", "kind", "zone", "low_pct", "high_pct", "low_rpm", "high_rpm", "low_kmh", "high_kmh", )` |  |
| 698 | `NEWEST` | `"SELECT w.id, w.created_utc, v.id AS version_id, v.version_no, v.created_utc AS updated_utc " "FROM workouts w JOIN workout_versions v ON v.workout_id = w.id " "AND v.version_no = (SELECT MAX(version_no) FROM workout_versions WHERE workout_id = w.id) " "WHERE w.athlete_id = ? AND w.deleted_utc IS NULL"` |  |

### `zones.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 19 | `HR_PERCENTS` | `(50, 60, 70, 80, 90)` | % of max HR: Z1 to Z5 floors (Garmin's default model) |
| 20 | `POWER_PERCENTS` | `(55, 75, 90, 105, 120, 150)` | % of FTP: Z2 to Z7 starts (Garmin's default model) |
| 21 | `HR_ZONES` | `5` |  |
| 22 | `HR_NAMES` | `("Warm Up", "Easy", "Aerobic", "Threshold", "Maximum")` | Garmin's heart rate zone names, Z1 to Z5 |
| 23 | `POWER_NAMES` | `("Active Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max", "Anaerobic", "Neuromuscular")` |  |
| 24 | `POWER_ZONES` | `7` |  |
| 25 | `BELOW_Z1` | `0` | heart rate positions outside Z1 to Z5 |
| 25 | `ABOVE_MAX` | `6` | heart rate positions outside Z1 to Z5 |
| 26 | `COASTING` | `0` | power position for 0 W |

### `routes/accounts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 72 | `MAX_FAILED_LOGINS` | `5` |  |
| 73 | `LOCK_MINUTES` | `15` |  |

### `routes/calendar.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 24 | `SHOW_KEY` | `"calendar_show"` | the athlete's Filter by Category choice, kept in their browser's login session |
| 25 | `WEEKLY_KEY` | `"calendar_weekly"` | Weekly Totals on or off, kept the same way |

### `routes/pages.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 121 | `MESSAGE_STATUS` | `{"noted": "Read", "not_relevant": "Not relevant", "closed": "Closed with its suggestion"}` |  |
| 167 | `BREAK_NAMES` | `{"easy_week": "Planned easy week", "training_break": "Training break", "other": "Something else"}` |  |
| 420 | `COACH_LANDING` | `{"questions": "#coach-questions", "note": "#coach-note"}` | coach-questions", "note": "#coach-note"} |

### `routes/profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 17 | `SECTIONS` | `( ("goals", "Goals"), ("riding", "Current riding"), ("days", "Training days"), ("indoor", "Indoor setup"), ("bikes", "Bikes"), ("injuries", "Injuries and niggles"), ("preferences", "Training preferences"), ("other", "Other activities"), ("coach", "Coach settings"), ("about", "About you"), ("biomechanics", "Biomechanics"), ("bike-fit", "Bike fit"), )` |  |
| 34 | `SECTION_SLUGS` | `{ "current_training": "riding", "injuries": "injuries", "training_preferences": "preferences", "other_activities": "other", }` |  |

### `routes/settings.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 39 | `SECTIONS` | `( ("figures", "Your figures", False), ("ftp", "FTP", False), ("set-hr", "Watts at set HR", False), ("workout-scoring", "Workout scoring", False), ("garmin-key", "Garmin key", False), ("garmin-connect", "Garmin Connect", False), ("onboarding", "Onboarding", False), ("anthropic-key", "Anthropic key", True), ("map-key", "Map key", True), ("signup", "Sign-up", True), ("reset", "Reset coach profiles", True), )` |  |

### `routes/workouts.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 23 | `DURATIONS` | `{ # the builder's Duration types, as Connect's (WKT-002); Heart Rate and Power take Below or Above "time": "Time", "distance": "Distance", "lap_press": "Lap Button Press", "calories": "Calories", "hr": "Heart Rate", "power": "Power", }` |  |
| 31 | `SLOTS` | `("p", "s")` | primary and secondary target |
| 32 | `TARGET_FIELDS` | `("kind", "pzone", "hzone", "plow", "phigh", "hlow", "hhigh", "clow", "chigh", "slow", "shigh")` |  |
| 33 | `STEP_FIELDS` | `( "type", "duration_kind", "duration", "distance", "kcal", "hr_cond", "hr_pct", "pw_cond", "pw_pct", "note", *(f"{slot}-{f}" for slot in SLOTS for f in TARGET_FIELDS), )` |  |
| 46 | `BLANK_STEP` | `{"item": "step", **dict.fromkeys(STEP_FIELDS, ""), "hr_cond": "below", "pw_cond": "above"}` |  |
| 47 | `NEW_STEP` | `{ **BLANK_STEP, "type": "active", "duration_kind": "time", "duration": "5:00", "p-kind": "open", "s-kind": "open", }` |  |
| 55 | `NEW_RECOVER` | `{**NEW_STEP, "type": "recover", "duration": "2:00"}` |  |
| 56 | `ACTION` | `re.compile(r"^(save\|add_step\|add_repeat\|add_in:\d+\|(up\|down\|remove\|copy):\d+(\.\d+)?)$")` |  |
| 57 | `CLOCK` | `re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})$")` |  |
| 58 | `DECIMAL` | `re.compile(r"^\d+(\.\d+)?$")` |  |

### `tools/effort_sweep.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 20 | `EFFORT_LEVELS` | `("low", "medium", "high")` |  |

### `tools/fit_profile.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 12 | `OUT` | `Path(__file__).resolve().parent.parent / "docs" / "ref" / "fit-profile.md"` |  |

### `tools/fit_schema.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 20 | `ROOT` | `Path(__file__).resolve().parent.parent` |  |
| 27 | `STEP_NAME` | `"fit_tables"` |  |

### `migrations/0002_new_data_model.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 42 | `HISTORY` | `f"""source TEXT NOT NULL REFERENCES sources(key), {utc_col("created_utc")}, {utc_col("replaced_utc", required=False)}, CHECK (replaced_utc IS NULL OR replaced_utc >= created_utc)"""` |  |
| 48 | `REPLACED` | `( "athletes", "settings", "activities", "ftp_history", "activity_log", "test_efforts", "onboarding", "suggestions", "data_profile", )` |  |
| 60 | `TABLES` | `f""" CREATE TABLE tags ( key TEXT PRIMARY KEY, name TEXT NOT NULL, group_name TEXT NOT NULL, description TEXT NOT NULL, sort_order INTEGER NOT NULL ) STRICT; CREATE TABLE effort_kinds (key TEXT PRIMARY KEY, name TEXT NOT NULL, sort_order INTEGER NOT NULL) STRICT; CREATE TABLE goal_measures (key TEXT PRIMARY KEY, name TEXT NOT NULL) STRICT; CREATE TABLE profile_section_kinds (key TEXT PRIMARY KEY, name TEXT NOT NULL, schema_version INTEGER NOT NULL) STRICT; CREATE TABLE sources (key TEXT PRIMARY KEY) STRICT; CREATE TABLE event_kinds (key TEXT PRIMARY KEY) STRICT; CREATE TABLE new_athletes ( id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, {bool_col("is_admin", 0)}, {date_col("birth_date", required=False)}, set_hr_bpm INTEGER CHECK (set_hr_bpm IS NULL OR set_hr_bpm BETWEEN 60 AND 200), figures_rev INTEGER NOT NULL DEFAULT 0 CHECK (figures_rev >= 0), failed_logins INTEGER NOT NULL DEFAULT 0 CHECK (failed_logins >= 0), {utc_col("locked_until_utc", required=False)}, {utc_col("created_utc")} ) STRICT; CREATE TABLE garmin_links ( athlete_id INTEGER PRIMARY KEY REFERENCES athletes(id) ON DELETE CASCADE, key_enc TEXT, {date_col("key_expires_date", required=False)}, {bool_col("history_done", 0)}, {utc_col("last_activity_sync_utc", required=False)}, {utc_col("last_health_attempt_utc", required=False)}, {date_col("health_done_date", required=False)}, {date_col("weigh_ins_fetched_date", required=False)} ) STRICT; CREATE TABLE athlete_figures ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, kind TEXT NOT NULL CHECK (kind IN ('max_hr_bpm', 'weight_kg')), value REAL NOT NULL, source TEXT NOT NULL REFERENCES sources(key), {date_col("valid_from_date")}, suggestion_id INTEGER REFERENCES suggestions(id) ON DELETE SET NULL, {utc_col("created_utc")}, UNIQUE (athlete_id, kind, valid_from_date), CHECK (kind <> 'max_hr_bpm' OR (value BETWEEN 100 AND 230 AND value = CAST(value AS INTEGER))), CHECK (kind <> 'weight_kg' OR value BETWEEN 30 AND 200) ) STRICT; CREATE TABLE new_ftp_history ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, {date_col("valid_from_date")}, ftp_w INTEGER NOT NULL CHECK (ftp_w BETWEEN 30 AND 600), source TEXT NOT NULL REFERENCES sources(key), activity_id INTEGER REFERENCES activities(id) ON DELETE SET NULL, suggestion_id INTEGER REFERENCES suggestions(id) ON DELETE SET NULL, {utc_col("created_utc")}, UNIQUE (athlete_id, valid_from_date) ) STRICT; CREATE TABLE weigh_ins ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, {date_col("measured_date")}, {utc_col("measured_utc", required=False)}, weight_kg REAL NOT NULL CHECK (weight_kg BETWEEN 20 AND 300), body_fat_pct REAL CHECK (body_fat_pct IS NULL OR body_fat_pct BETWEEN 0 AND 100), body_water_pct REAL CHECK (body_water_pct IS NULL OR body_water_pct BETWEEN 0 AND 100), muscle_mass_kg REAL CHECK (muscle_mass_kg IS NULL OR muscle_mass_kg > 0), bone_mass_kg REAL CHECK (bone_mass_kg IS NULL OR bone_mass_kg > 0), visceral_fat_rating INTEGER CHECK (visceral_fat_rating IS NULL OR visceral_fat_rating >= 0), physique_rating INTEGER CHECK (physique_rating IS NULL OR physique_rating >= 0), garmin_source TEXT, UNIQUE (athlete_id, measured_utc) ) STRICT; CREATE TABLE new_activities ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, garmin_id TEXT NOT NULL, {utc_col("start_utc")}, start_local TEXT NOT NULL CHECK (start_local IS strftime('%Y-%m-%dT%H:%M:%S', start_local)), local_date TEXT GENERATED ALWAYS AS (substr(start_local, 1, 10)) VIRTUAL, sport TEXT NOT NULL, sub_sport TEXT, indoor INTEGER CHECK (indoor IS NULL OR indoor IN (0, 1)), name TEXT, course_name TEXT, duration_s REAL CHECK (duration_s IS NULL OR duration_s >= 0), distance_m REAL CHECK (distance_m IS NULL OR distance_m >= 0), fit_path TEXT, garmin_summary_json TEXT NOT NULL CHECK (json_valid(garmin_summary_json)), {utc_col("imported_utc")}, UNIQUE (athlete_id, garmin_id), CHECK ((sport = 'cycling') = (indoor IS NOT NULL)) ) STRICT; CREATE TABLE activity_metrics ( activity_id INTEGER PRIMARY KEY REFERENCES activities(id) ON DELETE CASCADE, reader_version INTEGER NOT NULL, figures_rev INTEGER NOT NULL, {utc_col("processed_utc")}, error TEXT, -- Garmin's figures, from the FIT file's session message, as Garmin recorded them timer_s REAL CHECK (timer_s IS NULL OR timer_s >= 0), total_distance_m REAL CHECK (total_distance_m IS NULL OR total_distance_m >= 0), ascent_m REAL, energy_kcal INTEGER, avg_power_w INTEGER, normalized_power_w INTEGER, max_power_w INTEGER, avg_hr_bpm INTEGER, max_hr_bpm INTEGER, avg_cadence_rpm INTEGER, work_kj REAL, training_stress REAL, intensity_factor REAL, garmin_ftp_w INTEGER, garmin_training_load REAL, garmin_aerobic_effect REAL, garmin_anaerobic_effect REAL, device_rpe INTEGER CHECK (device_rpe IS NULL OR device_rpe BETWEEN 1 AND 10), device_feel INTEGER CHECK (device_feel IS NULL OR device_feel BETWEEN 0 AND 100), avg_temperature_c REAL, avg_respiration_brpm REAL, left_balance_pct REAL, right_balance_pct REAL, time_standing_s REAL, stand_count INTEGER, -- Rally pedal dynamics. Power phase angles: start, end, arc length and centre, in degrees left_pco_mm INTEGER, right_pco_mm INTEGER, left_power_phase_start_deg REAL, left_power_phase_end_deg REAL, left_power_phase_arc_deg REAL, left_power_phase_centre_deg REAL, right_power_phase_start_deg REAL, right_power_phase_end_deg REAL, right_power_phase_arc_deg REAL, right_power_phase_centre_deg REAL, left_peak_phase_start_deg REAL, left_peak_phase_end_deg REAL, left_peak_phase_arc_deg REAL, left_peak_phase_centre_deg REAL, right_peak_phase_start_deg REAL, right_peak_phase_end_deg REAL, right_peak_phase_arc_deg REAL, right_peak_phase_centre_deg REAL, left_torque_effectiveness_pct REAL, right_torque_effectiveness_pct REAL, pedal_smoothness_pct REAL, -- Garmin's settings as recorded in the file (zones message, user profile, zone targets). -- Kept for the copy-to-Garmin reminder and reference only; never used as the athlete's figures. garmin_threshold_hr_bpm INTEGER, garmin_zones_max_hr_bpm INTEGER, garmin_resting_hr_bpm INTEGER, garmin_profile_weight_kg REAL, garmin_profile_age INTEGER, garmin_profile_gender TEXT, garmin_profile_height_m REAL, garmin_profile_resting_hr_bpm INTEGER, garmin_profile_default_max_hr_bpm INTEGER, garmin_target_max_hr_bpm INTEGER, garmin_target_threshold_hr_bpm INTEGER, garmin_target_ftp_w INTEGER, garmin_target_hr_method TEXT, -- CycloTron's figures, calculated from the file with the athlete's figures for the ride's date ftp_used_w INTEGER, max_hr_used_bpm INTEGER, variability_index REAL, efficiency_factor REAL, hr_drift_pct REAL, {bool_col("steady")}, max_hr_5s_bpm INTEGER, {bool_col("chest_strap")}, np_check_w INTEGER, base TEXT CHECK (base IS NULL OR base IN ('easy', 'steady_z2', 'tempo', 'mixed')), suggested_tag TEXT REFERENCES tags(key), below_ftp_s INTEGER, below_ftp_kj REAL, above_ftp_s INTEGER, above_ftp_kj REAL, w_prime_used_kj REAL, above_cp_kj REAL, -- Shown on the ride page only, never queried devices_json TEXT CHECK (devices_json IS NULL OR json_valid(devices_json)), events_json TEXT CHECK (events_json IS NULL OR json_valid(events_json)) ) STRICT; CREATE TABLE activity_best_efforts ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, duration_s INTEGER NOT NULL CHECK (duration_s > 0), power_w INTEGER NOT NULL CHECK (power_w >= 0), start_s INTEGER NOT NULL CHECK (start_s >= 0), PRIMARY KEY (activity_id, duration_s) ) STRICT; CREATE TABLE activity_efforts ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, seq INTEGER NOT NULL, kind TEXT NOT NULL REFERENCES effort_kinds(key), start_s INTEGER NOT NULL CHECK (start_s >= 0), duration_s INTEGER NOT NULL CHECK (duration_s > 0), avg_power_w INTEGER, max_power_w INTEGER, pct_ftp INTEGER, avg_hr_bpm INTEGER, PRIMARY KEY (activity_id, seq) ) STRICT; CREATE TABLE activity_laps ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, lap_no INTEGER NOT NULL, lap_trigger TEXT, start_s INTEGER, duration_s REAL, avg_power_w INTEGER, normalized_power_w INTEGER, avg_hr_bpm INTEGER, max_hr_bpm INTEGER, PRIMARY KEY (activity_id, lap_no) ) STRICT; CREATE TABLE activity_zone_seconds ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, source TEXT NOT NULL CHECK (source IN ('cyclotron', 'garmin')), kind TEXT NOT NULL CHECK (kind IN ('hr', 'power')), zone INTEGER NOT NULL CHECK (zone BETWEEN 0 AND 15), -- position in the zone list; 0 = below Z1 / coasting low_value REAL, high_value REAL, seconds REAL NOT NULL CHECK (seconds >= 0), PRIMARY KEY (activity_id, source, kind, zone) ) STRICT; CREATE TABLE activity_durability ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, after_kj INTEGER NOT NULL CHECK (after_kj > 0), duration_s INTEGER NOT NULL CHECK (duration_s > 0), power_w INTEGER NOT NULL CHECK (power_w >= 0), PRIMARY KEY (activity_id, after_kj, duration_s) ) STRICT; CREATE TABLE activity_hr_minutes ( activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE, minute INTEGER NOT NULL CHECK (minute >= 0), avg_hr_bpm INTEGER NOT NULL, avg_power_w INTEGER NOT NULL CHECK (avg_power_w >= 0), PRIMARY KEY (activity_id, minute) ) STRICT; CREATE TABLE activity_streams ( activity_id INTEGER PRIMARY KEY REFERENCES activities(id) ON DELETE CASCADE, stream_format INTEGER NOT NULL, streams_blob BLOB NOT NULL ) STRICT; CREATE TABLE new_activity_log ( activity_id INTEGER PRIMARY KEY REFERENCES activities(id) ON DELETE CASCADE, tag TEXT REFERENCES tags(key), notes TEXT, typed_rpe INTEGER CHECK (typed_rpe IS NULL OR typed_rpe BETWEEN 1 AND 10), typed_feel INTEGER CHECK (typed_feel IS NULL OR typed_feel BETWEEN 0 AND 100), {utc_col("updated_utc")} ) STRICT; CREATE TABLE new_test_efforts ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, activity_id INTEGER REFERENCES activities(id) ON DELETE SET NULL, {date_col("test_date")}, kind TEXT NOT NULL CHECK (kind IN ('5min', '20min')), power_w INTEGER NOT NULL CHECK (power_w > 0), lap_power_w INTEGER CHECK (lap_power_w IS NULL OR lap_power_w > 0), {utc_col("created_utc")} ) STRICT; CREATE TABLE new_suggestions ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, kind TEXT NOT NULL CHECK (kind IN ('max_hr', 'ftp')), value INTEGER NOT NULL CHECK (value > 0), reason TEXT NOT NULL, activity_id INTEGER REFERENCES activities(id) ON DELETE SET NULL, status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'accepted', 'dismissed')), {utc_col("created_utc")} ) STRICT; CREATE TABLE health_days ( athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, {date_col("day_date")}, sleep_score INTEGER CHECK (sleep_score IS NULL OR sleep_score BETWEEN 0 AND 100), sleep_s INTEGER CHECK (sleep_s IS NULL OR sleep_s >= 0), hrv_ms INTEGER, hrv_low_ms INTEGER, hrv_high_ms INTEGER, hrv_status TEXT, resting_hr_bpm INTEGER, body_battery_max INTEGER CHECK (body_battery_max IS NULL OR body_battery_max BETWEEN 0 AND 100), stress_avg INTEGER CHECK (stress_avg IS NULL OR stress_avg BETWEEN 0 AND 100), {utc_col("updated_utc")}, PRIMARY KEY (athlete_id, day_date) ) STRICT; CREATE TABLE health_raw_days ( athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, {date_col("day_date")}, kind TEXT NOT NULL, data_json TEXT NOT NULL CHECK (json_valid(data_json)), {utc_col("fetched_utc")}, PRIMARY KEY (athlete_id, day_date, kind) ) STRICT; CREATE TABLE health_raw_ranges ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, kind TEXT NOT NULL, {date_col("start_date")}, {date_col("end_date")}, data_json TEXT NOT NULL CHECK (json_valid(data_json)), {utc_col("fetched_utc")}, CHECK (end_date >= start_date) ) STRICT; CREATE TABLE profile_sections ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, section TEXT NOT NULL REFERENCES profile_section_kinds(key), content_json TEXT NOT NULL CHECK (json_valid(content_json) AND json_type(content_json) = 'object'), schema_version INTEGER NOT NULL, {HISTORY} ) STRICT; CREATE TABLE profile_goals ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, type TEXT NOT NULL CHECK (type IN ('metric', 'event', 'general')), measure TEXT REFERENCES goal_measures(key), target TEXT, {date_col("by_date", required=False)}, note TEXT, {HISTORY}, CHECK ((type = 'metric') = (measure IS NOT NULL)) ) STRICT; CREATE TABLE profile_training_days ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, iso_weekday INTEGER NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7), {bool_col("long_day", 0)}, {HISTORY} ) STRICT; CREATE TABLE profile_archive ( id INTEGER PRIMARY KEY, athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, section TEXT NOT NULL, label TEXT, content TEXT NOT NULL, source TEXT NOT NULL, {utc_col("created_utc")}, {utc_col("replaced_utc", required=False)} ) STRICT; CREATE TABLE new_onboarding ( athlete_id INTEGER PRIMARY KEY REFERENCES athletes(id) ON DELETE CASCADE, status TEXT NOT NULL CHECK (status IN ('in_progress', 'done')), {utc_col("started_utc")}, {utc_col("finished_utc", required=False)} ) STRICT; CREATE TABLE onboarding_messages ( athlete_id INTEGER NOT NULL REFERENCES athletes(id) ON DELETE CASCADE, seq INTEGER NOT NULL CHECK (seq >= 1), role TEXT NOT NULL CHECK (role IN ('athlete', 'coach')), content TEXT NOT NULL, {utc_col("created_utc", required=False)}, PRIMARY KEY (athlete_id, seq) ) STRICT; CREATE TABLE new_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT; CREATE TABLE event_log ( id INTEGER PRIMARY KEY, athlete_id INTEGER REFERENCES athletes(id) ON DELETE SET NULL, {utc_col("at_utc")}, kind TEXT NOT NULL REFERENCES event_kinds(key), status TEXT NOT NULL CHECK (status IN ('ok', 'warning', 'error')), message TEXT NOT NULL ) STRICT; CREATE TABLE new_data_profile ( athlete_id INTEGER PRIMARY KEY REFERENCES athletes(id) ON DELETE CASCADE, {utc_col("built_utc")}, data_json TEXT NOT NULL CHECK (json_valid(data_json)) ) STRICT; """` |  |
| 411 | `AFTER` | `""" CREATE INDEX activities_by_athlete_date ON activities (athlete_id, local_date); CREATE INDEX activity_metrics_suggested_tag ON activity_metrics (suggested_tag); CREATE INDEX activity_efforts_kind ON activity_efforts (kind); CREATE INDEX activity_log_tag ON activity_log (tag); CREATE INDEX athlete_figures_athlete ON athlete_figures (athlete_id); CREATE INDEX athlete_figures_suggestion ON athlete_figures (suggestion_id); CREATE INDEX ftp_history_activity ON ftp_history (activity_id); CREATE INDEX ftp_history_suggestion ON ftp_history (suggestion_id); CREATE INDEX weigh_ins_by_athlete_date ON weigh_ins (athlete_id, measured_date); CREATE INDEX test_efforts_by_athlete_date ON test_efforts (athlete_id, test_date); CREATE INDEX test_efforts_activity ON test_efforts (activity_id); CREATE INDEX suggestions_by_athlete_status ON suggestions (athlete_id, status); CREATE INDEX suggestions_activity ON suggestions (activity_id); CREATE INDEX health_raw_ranges_athlete ON health_raw_ranges (athlete_id); CREATE INDEX profile_sections_section ON profile_sections (section); CREATE UNIQUE INDEX profile_sections_current ON profile_sections (athlete_id, section) WHERE replaced_utc IS NULL; CREATE INDEX profile_goals_athlete ON profile_goals (athlete_id); CREATE INDEX profile_goals_measure ON profile_goals (measure); CREATE UNIQUE INDEX profile_training_days_current ON profile_training_days (athlete_id, iso_weekday) WHERE replaced_utc IS NULL; CREATE INDEX profile_archive_athlete ON profile_archive (athlete_id); CREATE INDEX event_log_by_athlete ON event_log (athlete_id, at_utc); CREATE INDEX event_log_kind ON event_log (kind); CREATE VIEW athlete_weight AS SELECT athlete_id, weight_kg, weight_date, source FROM (SELECT athlete_id, weight_kg, weight_date, source, ROW_NUMBER() OVER (PARTITION BY athlete_id ORDER BY weight_date DESC, at DESC) AS n FROM (SELECT athlete_id, weight_kg, measured_date AS weight_date, 'weigh_in' AS source, COALESCE(measured_utc, '') AS at FROM weigh_ins UNION ALL SELECT athlete_id, value, valid_from_date, source, created_utc FROM athlete_figures WHERE kind = 'weight_kg')) WHERE n = 1; CREATE VIEW activity_effort AS SELECT a.id AS activity_id, COALESCE(m.device_rpe, l.typed_rpe) AS rpe, CASE WHEN m.device_rpe IS NOT NULL THEN 'device' WHEN l.typed_rpe IS NOT NULL THEN 'typed' END AS rpe_source, COALESCE(m.device_feel, l.typed_feel) AS feel, CASE WHEN m.device_feel IS NOT NULL THEN 'device' WHEN l.typed_feel IS NOT NULL THEN 'typed' END AS feel_source FROM activities a LEFT JOIN activity_metrics m ON m.activity_id = a.id LEFT JOIN activity_log l ON l.activity_id = a.id; """` |  |
| 465 | `TRIGGERS` | `same_athlete_triggers("test_efforts") + same_athlete_triggers("ftp_history") + same_athlete_triggers("suggestions") + figures_rev_triggers("ftp_history") + figures_rev_triggers("test_efforts") + figures_rev_triggers("athlete_figures", "{row}.kind = 'max_hr_bpm'")` |  |
| 474 | `TAGS` | `[ ("easy", "Easy", "Training", "Recovery spin, Z1"), ("endurance", "Endurance", "Training", "Steady aerobic riding, Z2"), ("tempo", "Tempo", "Training", "Z3 efforts with rests"), ("sweet_spot", "Sweet spot", "Training", "Just below FTP, 88-94%"), ("threshold", "Threshold", "Training", "At FTP, 95-105%, or over-unders"), ("vo2max", "VO2 max", "Training", "Z5, 106-120%, with rests"), ("anaerobic", "Anaerobic", "Training", "Z6+, over 120%, short and hard"), ("test_5min", "5-minute test", "Tests", "Hardest 5 min you can hold"), ("test_20min", "20-minute test", "Tests", "Hard, steady 20 min; sets FTP"), ("group", "Group", "Rides and events", "Unstructured, mixed efforts"), ("gran_fondo", "Gran fondo", "Rides and events", "Mass-start sportive"), ("brevet", "Brevet", "Rides and events", "Randonnée, 200 km or more"), ("commute", "Commute", "Rides and events", "Riding to get somewhere, incl. city bike"), ]` |  |
| 489 | `EFFORT_KINDS` | `[ ("tempo", "tempo"), ("sweet_spot", "sweet spot"), ("threshold", "threshold"), ("vo2max", "VO2 max"), ("anaerobic", "anaerobic"), ("sprint", "sprint"), ]` |  |
| 497 | `GOAL_MEASURES` | `[ ("watts_at_z2", "Watts at the middle of Z2"), ("ftp", "FTP"), ("best_5min", "Best 5-minute power"), ("best_20min", "Best 20-minute power"), ("weight", "Weight"), ("other", "Other"), ]` |  |
| 505 | `SECTION_KINDS` | `[ ("background", "Sport background"), ("current_training", "Current riding and typical week"), ("indoor_setup", "Indoor setup"), ("kit", "Bikes"), ("biomechanics", "Biomechanical data"), ("injuries", "Injuries and niggles"), ("training_preferences", "Training preferences"), ("other_activities", "Other activities that matter"), ("coach_settings", "Coach settings"), ("notes", "Other notes from the athlete"), ]` |  |
| 517 | `SOURCES` | `["settings", "onboarding", "chat", "coach", "manual", "test", "ride", "suggestion", "weigh_in"]` |  |
| 518 | `OLD_SOURCES` | `{"weigh-in": "weigh_in"}` |  |
| 519 | `EVENT_KINDS` | `["account", "activities", "background", "backup", "coach", "database", "health", "history", "processing"]` |  |
| 520 | `TEXT_SECTIONS` | `("background", "notes", "biomechanics")` |  |
| 521 | `RETIRED_SECTIONS` | `("garmin_check",)` |  |
| 522 | `ROLES` | `{"user": "athlete", "assistant": "coach"}` |  |
| 523 | `INDOOR_SUB_SPORTS` | `("indoor_cycling", "virtual_activity")` |  |
| 524 | `WEEKDAYS` | `{day: n for n, day in enumerate(profile_models.DAYS, start=1)}` |  |

### `migrations/__init__.py`

| Line | Name | Value | v1 comment |
| --- | --- | --- | --- |
| 29 | `MIN_SQLITE` | `(3, 38, 0)` |  |
| 30 | `FOLDER` | `Path(__file__).parent` |  |
| 31 | `FILE_NAME` | `re.compile(r"^(\d{4})_[a-z0-9_]+\.(sql\|py)$")` |  |

### `migrations/` (SQL)

Rows and checks the SQL migrations set that the figures depend on:

- `0011_flags.sql`: flag rule `recovery` (Recovery): priority 1, kind advice, every input level 1, exempt from weekly limit 1
- `0011_flags.sql`: flag rule `ftp_retest` (FTP retest): priority 2, kind advice, every input level 0, exempt from weekly limit 0
- `0011_flags.sql`: flag rule `ftp_raise` (FTP raise): priority 3, kind suggestion, every input level 0, exempt from weekly limit 1
- `0011_flags.sql`: flag rule `max_hr_raise` (Max HR raise): priority 4, kind suggestion, every input level 0, exempt from weekly limit 1
- `0011_flags.sql`: flag rule `load_level` (Load level): priority 5, kind advice, every input level 0, exempt from weekly limit 0
- `0011_flags.sql`: flag rule `intensity_mix` (Intensity mix): priority 6, kind advice, every input level 0, exempt from weekly limit 0
- `0011_flags.sql`: flag rule `fitness` (Fitness): priority 7, kind observation, every input level 1, exempt from weekly limit 0
- `0017_coach_messages.sql`: flag rule `sleep` (Sleep): priority 8, kind advice, every input level 1, exempt from weekly limit 0
- `0017_coach_messages.sql`: flag rule `weight` (Weight): priority 9, kind observation, every input level 1, exempt from weekly limit 0
- `0014_p1_data_model.sql`: `watts_per_beat  REAL GENERATED ALWAYS AS (avg_power_w / avg_hr_bpm) STORED,`

## Part E. Edge cases carried from v1's code

These came from Gemini's re-check of 10 December. I checked each one against v1's code at v1.1.1. They are fine-grained behaviours that the rules in Part C leave out. All are carried. D3 ports the matching v1 tests, and it adds one test for each line below where v1 has none. Where v1 disagrees with itself, the line says so and D3 picks one value; until then it is marked **Open**.

1. **Timeline** (`timeline.py:80-81, 196, 208-211`): with no timer events the whole file is one block. A missing speed never counts as standing still. A pause joined to a stop becomes one stop; its gap and seconds are added together.
2. **FIT reading** (`fit_reader.py:62-64, 77-79, 171-193`): files that are not activities (file type ≠ 4) are ignored. Laps go to sessions by first lap index and lap count, falling back to timestamps. Other messages go to the first session whose span holds their time, ends included.
3. **Processing** (`processing.py:98-111, 156-183, 201-259`): local start = UTC start + the file's own offset, falling back to Garmin's local start; this sets the ride's day. "Workout followed" needs both a lap with a workout step and a workout step row. All-zero power skips every power figure. No FTP also skips the energy split and steady blocks, and ride parts fall back to HR. VI and EF are kept to 2 decimals.
4. **Last hour, drift, durability, best efforts, IF/TSS** (`metrics.py:41-140`): last hour compares minutes 15-74 with the last 60 minutes, using HR within 4 bpm of the rounded median; watts rounded to whole numbers; change % to 1 decimal; none when the early figure is 0. Drift splits the ride in half, the extra second going to the second half; 0 bpm is not skipped (also for max HR over 5 s). Durability needs a weight, treats missing watts as 0 and searches after the threshold second. Best efforts take the earliest window on a tie. TSS uses the unrounded IF; IF is kept to 3 decimals.
5. **Zones** (`zones.py:53, 69-80, 97`): HR exactly at max stays in Z5; Above max starts at max + 1. HR zone time skips 0 bpm and is none when there is no HR. Power at 0 W or less is coasting.
6. **Ride zone table** (`activity_zones.py:33, 62, 88-105`): the Above max row shows only with 1 s or more. Its power-curve comparison periods are 28, 91 and 365 days and all time, unlike the trends curves (30, 90, 365). This belongs to v1's ride display, which v2 leaves out (C.18).
7. **TRIMP** (`load.py:30-31, 42`): resting HR at or above max HR is an error; no HR gives no load (none, not 0).
8. **Ride parts and energy split** (`ride_parts.py:68-288`): without FTP or power, the base uses 1 s HR, with Above max counted as Z5 and "below Z1" counted as Z1 after the most common zone is picked. Rolling windows shrink at the ride's end. Efforts of a minute or more are rounded to the nearest half minute. The breakdown lists kinds hardest first, sprints last. W′ drains only above CP (strictly), is not held at 0, kJ to 1 decimal, % whole.
9. **Steady blocks** (`steady_blocks.py:68-111`, `0014_p1_data_model.sql:25`): Z2 uses whole-watt zone edges; the quality band uses the unrounded 76-105% of FTP. A block needs one reading and an average above 0 (no 50% check). Average power and HR are kept to 1 decimal before watts per beat is worked out.
10. **Sections and the coach timeline** (`sections.py:118-358`, `coach_timeline.py:43-105`): the steepest part is the one with most gain at 3% or more (shortest on a tie) and needs 3 m after trimming. A descent holding a ClimbPro climb is not trimmed. Section speed = length ÷ time. Section HR does not skip 0 bpm. Each section also carries its end HR zone and its pause count. Thirds are rounded; none under 3 s; a partial last hour from 3 h. In the coach timeline a second ClimbPro start replaces the first, laps are called "step" when the FIT file holds a workout (any `fit_workout` row, not the stricter "workout followed" test of Part E 3), and speed is rounded to 0.1 km/h before stops are found (so 0.95 km/h is moving).
11. **Workout execution** (`execution.py:70-191`): 3 s power smoothing has no coverage minimum and shrinks at the start. Custom targets: above 1000 = watts, else % FTP; above 100 = bpm, else % max HR; target 0 = custom; absolute targets need no FTP or max HR; power Z7 is stored as 10 000. Step and workout scores and completed % are kept to 1 decimal; completed % counts only laps tied to a step.
12. **Athlete records and typical figures** (`data_profile.py:81-167`): records use days −89 to 0 and −41 to 0; a new record must be strictly higher, so the earliest ride wins a tie. Coverage checks only the all-rides record. Typical figures use −41 to 0, count untagged rides, ignore zero values and round each IF to 2 decimals before the median.
13. **Progress** (`progress.py:105-321`): the watts-at-set-HR fallback fit needs an HR spread (population variance 9 or more) and a slope above 0. The watts-at-set-HR series has one point per day with a counting Endurance ride, each from that day's Endurance rides over days −27 to 0. Suggested set HR uses all cycling rides with HR minutes. Direction is up or down beyond ±2% against the latest point 28 or more days back (flat when that was 0). Estimated FTP = 95% rounded half-up (FTP from a test uses Python's rounding, `ftp.py:100`: **Open**, D3 uses one), latest ride on a tie, all rides included. The sleep tile shows only when the latest health day is today.
14. **Trends** (`trends.py:118-434`): the fitness line is grey without an EF baseline; it compares each of the last 2 Endurance rides with the week before. A watts-at-HR baseline restarts after 42 full days on a new set HR; daily figures are not cut at breaks. Recovery, sleep and weight marks use strictly below the 20th or above the 80th percentile; when today can be judged but day −1 or −2 is missing, recovery and sleep return 0 and weight returns "none". Weight uses Garmin weigh-ins only and needs a 1% change on all 3 days.
15. **Tag check** (`tag_check.py:21-59`, `0020_tag_check.sql:13-25`): v1 checked rides from 3 December 2026 (Part B 18: v2 checks all). The 35% limit uses a small float tolerance. Total zone time includes coasting, below Z1 and Above max.
16. **Suggestions** (`suggestions.py:45-134`): an FTP raise rounds the test FTP to whole watts before comparing with 103% of current FTP; at most one suggestion per kind per refresh, the highest. Garmin copy reminders fire only when the latest cycling file is dated on or after the new value.
17. **Flags** (`flags.py:225-521`, `0011_flags.sql`, `0017_coach_messages.sql`): poor feel checks all sports over 3 days. Comparable rides must end strictly before the window. The FTP retest RPE sign uses comparable rides from days −62 to −21 with the same label; the steps sign uses strictly under 70. The load peak window is the 21 days before a break starts, needing 2 breaks with load. Retest falls back to 21 days when either figure is missing. "Not relevant" stays quiet for 42 days from when it was set; "noted" repeats from the found date. The weekly limit counts flags found in the last 7 days except weekly-exempt rules (recovery, FTP raise, max HR raise). Each rule has a kind (advice, suggestion, observation); direction is used only for fitness and weight; one open flag per rule and direction.
18. **FTP, CP and weight** (`ftp.py:25-110`, `athlete_profile.py:93-271`, `0014_p1_data_model.sql:67-129`, `0016_weigh_in_bmi.sql:3`): no CP when 5-minute power is not above 20-minute power; CP whole watts, W′ 1 decimal. Same-day values: one per source, newest wins; a timed weigh-in beats an untimed one. Garmin weigh-ins: grams to kg (3 decimals), skip 0, BMI stored (10-80, 0 = none), duplicates dropped, latest weight to 1 decimal. BMI is stored only; it is not sent to the coach.
19. **Stored ride fields** (`activity_store.py:208-690`, `0005_session_figures.sql:156-165`): L/R balance decoded from Garmin's bitmask. Share above FTP whole %. Watts per beat 3 decimals. Garmin's zone settings read from the latest cycling session. Garmin's workout RPE ÷ 10: SQL used whole-number division, the display rounded half-up (**Open**, D3 uses half-up).
20. **Coach package** (`coach_package.py:179-900`): moving time only for runs, hikes and walks; no ascent or descent indoors; strength sends work time, total reps and total sets; Above max only with 1 s or more. Every sport gets 7-day and usual load; set HR, watts at set HR, EF and the fitness line only for cycling. Conditions are Lower, Normal or Higher against the usual range. A short note sends no timeline, sections, tables or conditions table.
21. **Note checks** (`coach_notes.py:73-188`): headline 1-120 characters, section title 1-80, at least one figure per section, conditions up to 240, question 1-400, its "changes" 1-300, a reason for each proposal; no extra fields. A reply is either questions or a note, never both or neither. A short note has no summary, sections, conditions or looking ahead; a full note needs a summary, conditions and a section.
22. **Athlete profile** (`profile.py:13-391`, `profile_models.py:26-141`): "no injuries" means none listed; a metric goal must have a measure and other goals must not (the target is optional). Biomechanics and bike fit are exempt from the note style. FTP and weight are filled in live, like watts at Z2. Length limits: free text 5000, fit 5000, notes 600, item notes 300, goal 500, target 120, names and areas 80, other activities 60. No extra fields; every change kept as a new version.
23. **Onboarding** (`onboarding.py:3-549`): birth date 1900 to before today (settings used 1920 to today: **Open**, D3 uses one); weight to 1 decimal; max HR whole. Choices 1-120 characters. Garmin's last 90 days summarised first (no Garmin estimates), confirmed, never asked again. One question at a time, plain text, no disclaimers, off-topic steered back. Current sports, unpowered trainers and bike fit later; goals read back before finishing. 5- and 20-minute tests suggested "when they feel ready". Personal details handled as v1's prompt says. Starts only once history is in, the API key is set and the coach is not paused; it resumes where it stopped.
24. **Workouts** (`workouts.py:5-316`, `0021_workouts_to_connect.sql:49-127`): zone targets power 1-7 and HR 1-5; "below/above" targets 50-100% max HR or 30-300% FTP, half-up. Rest and repeat steps have no target; repeat has no notes. A second target needs a first, of a different kind. One repeat level. "Skip last recovery" needs the last step to be recovery or rest. Speed low above 0 and no higher than high. Durations 1 or more. The 3-minute rule off ERG also applies when ERG is unknown, to both targets. Release 2.3.
25. **Plan matching** (`plan.py:11-358`): cycling rides only, matched by exact date and workout name, oldest ride first, one to one, earliest session on a tie. Matching by hand: same date, one to one, copies the tag. A session is missed when nothing matched and its day is past. Matched sessions cannot move; past sessions are never sent or removed in Connect; new versions and deletions change only today and later. Release 2.2.
26. **Connect delivery** (`connect_delivery.py:94-599`, `workout_fit.py:18-146`): sending needs FTP and max HR set. Estimated duration 0 when any step has no time. Units m/s, mm/s, ms, cm. "Skip last recovery" encoding as in v1. Calendar read: today to +14 days, CycloTron's own uploads left out, Garmin's renamed name preferred. Moves and job recovery as in v1. Release 2.3.
27. **Sync** (`sync.py:127-455`): unknown Garmin types containing "cycling" or "biking" become cycling; others keep their type, with no indoor flag. The full 14-entry sport map is in Part D. Sleep counts as arrived only when a sleep figure is non-zero; then the day's other figures are fetched for today and yesterday.
28. **Entry limits** (`routes/settings.py:179-308`, `routes/pages.py:183-536`, `routes/profile.py:156-160`, migrations 0002, 0005, 0015): set HR 60-200 (blank resets to Z2's middle). Weight accepts a comma; 30-200 typed, 20-300 from weigh-ins. Max HR 120-230 on screen, 100-230 in the database (D3 uses 120-230). Breaks: end on or after start, not in the future, one per start day. Bike fit kept when a bike is renamed by case only. Sleep end after start. Cycling rides have an indoor flag; indoor rides have a trainer mode.
29. **Coach rules from `coach_notes_v11.md`** (lines 54-156): six rules now in the Coaching methods tab: same-workout comparisons, never mention age, looking ahead, whole-section proposals, answers worked into the note, plain comparisons.
30. **Screen figures** (`card_training.py`, `card_health.py`, `sport_display.py`, `activity_page.py`, `activity_data.py`): Home and Health card figures (1-year intensity, load against usual, FTP and estimated FTP in W/kg, sleep need, bedtime regularity, Garmin HRV status, steps, weight change) are carried where the 2.0 and 2.1 screens show them. Ride and activity display figures (running-dynamics bands, gear %, strength per exercise, net kcal and so on) belong to v1's activity pages, which the brief replaces with the coaching page; they are left out (C.18).
