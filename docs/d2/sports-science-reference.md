# CycloTron Coach coaching methodology (D2)

Dec 10, 2026 · @JP

This is the method the app computes and the coach coaches from. For every figure it says three things: what it tells the coach, exactly how the app works it out, and what the coach is given and does with it. The text the coach is actually sent is the Coaching methods tab; section 12 lists the package it gets with each activity.

Where a published method gives a number, the number is used as published. Where none does and we still need one, it is marked **Choice** with the reason. Where nothing was found, it says **Not found** and the app does not make a number up. Sources are listed once, at the end.

In code all of this is one module, the sports-science module: pure formulas, no database or screen code, used by other modules only through its one small interface file (D3 defines it). Garmin's own estimates (FTP, max HR, VO2 max, Training Status, Training Effect, Body Battery, Sleep Score, stress) are never used.

## 1. Inputs

Every activity is worked out with the athlete's values **in force on that day**: FTP, max HR, weight, CP and W′. A change applies from its date only, so old activities never move.

| Input | Where it comes from |
| --- | --- |
| FTP, max HR, weight | Onboarding form, then only changes the athlete accepts (section 10) |
| Sex | Onboarding form. Needed only for the TRIMP constants (section 4). D3 adds the field |
| CP and W′ | CP test, or fitted from rides (section 7) |
| Resting HR, HRV, sleep | Garmin's morning readings. A day with none stays blank |
| Power, HR, cadence, speed, altitude, distance, temperature | FIT file, 1-second records |
| Laps, workout steps, ClimbPro climbs, RPE and feel | FIT file, as recorded |

## 2. Ride figures

**What they tell the coach:** how hard the ride was against the athlete's FTP, and how much stress it carried.

**How the app works them out:**

| Figure | Method |
| --- | --- |
| Normalised Power (NP) | 30-second rolling average of power, each value to the 4th power, mean of those, 4th root. Only for a ride or part longer than 30 s |
| Intensity Factor (IF) | NP ÷ FTP |
| TSS | seconds × NP × IF ÷ (FTP × 3600) × 100, which is hours × IF² × 100. One hour at FTP = 100 |
| Variability Index (VI) | NP ÷ average power |
| Work | Sum of power, in kJ |
| Pauses | The 30-second average runs over the whole 1-second stream; only moving seconds go into the final mean (intervals.icu's method, the only published one that handles auto-pause). Zeros while moving (coasting) count, as TrainingPeaks does. TSS uses timer time |

**What the coach gets and does:** NP, IF, TSS, VI and kJ for the ride and for each effort and lap. It reads a single ride's TSS with Coggan's guide: under 150 usually recovered next day; 150-300 gone by the second day; 300-450 some fatigue after two days; over 450 several days. VI tells it whether the ride was steady (TrainingPeaks: 1.00-1.02 for steady endurance, 1.20-1.35 for a hilly race). It knows IF and TSS are only as right as the FTP, which is why FTP suggestions exist.

## 3. Zones and time in zones

**What they tell the coach:** where the ride's time was spent.

**How the app works them out:** time in each zone from 1-second records.

| Power zone (Coggan) | % of FTP | HR zone (Garmin) | % of max HR |
| --- | --- | --- | --- |
| 1 Active recovery | under 55 | 1 | 50-60 |
| 2 Endurance | 55-75 | 2 | 60-70 |
| 3 Tempo | 75-90 | 3 | 70-80 |
| 4 Threshold | 90-105 | 4 | 80-90 |
| 5 VO2 max | 105-120 | 5 | 90-100 |
| 6 Anaerobic capacity | over 120 | | |

Coggan publishes whole-number gaps (55 then 56); the app closes them upward. Coggan gives level 7 (neuromuscular) no % range, so the app has no zone 7 until a source turns up (Open point 1). Zones are typed into Garmin from these tables, so watch and app agree.

**What the coach gets and does:** minutes in each power zone and each HR zone. It always names the system: Power Z2 or HR Z2, never just Z2 or Garmin Z2. It treats HR zones as approximate, because the same % of max HR means different things for different riders (Meixner 2025), and knows that the research "zone 2" sits between the two lactate thresholds and is not HR Z2.

## 4. Load, fitness, fatigue and form

**What they tell the coach:** how much training has built up, how tired the athlete is now, and how fresh they are for the next hard day. Other sports count here too.

**TRIMP (load per activity).** Every activity with heart rate gets Banister's TRIMP, summed second by second:

TRIMP = Σ (1/60) × ΔHR × A × e^(B × ΔHR), with ΔHR = (HR − resting HR) ÷ (max HR − resting HR), clamped to 0-1.

Men A = 0.64, B = 1.92; women A = 0.86, B = 1.67 (Cejuela Anta and Esteve-Lanao 2011). Summing per second instead of using one average HR is a **Choice** kept from v1: it counts the hard parts an average hides.

Resting HR = the mean of Garmin's resting HR over the 7 days ending on the activity's day, needing at least 3 readings. One morning is too noisy (typical error about 10%; Buchheit 2014 says average at least 3-4 days). The 7-day window is a **Choice** in line with that. With fewer than 3 readings, TRIMP waits and shows as missing, never as zero.

**Fitness, fatigue, form.** TrainingPeaks' model, run on daily TRIMP:

- Fitness today = fitness yesterday + (load today − fitness yesterday) ÷ 42
- Fatigue: the same with 7
- Form today = fitness yesterday − fatigue yesterday

**Choice:** run them on TRIMP, not TSS, because every activity with heart rate has TRIMP, power meter or not, so runs and hikes count. The cost is that heart rate lags short hard intervals, so TRIMP undercounts them; the coach is told this. TSS stays a per-ride figure. The two are never added together.

**Activities without heart rate.** Session RPE = RPE (0-10) × minutes (Haddad 2017). It is a different scale, so it is shown beside load and not added to it.

**RPE and feel.** Taken from the FIT file when the Edge recorded them (Garmin stores RPE × 10 and feel as 0-100 in five steps). When they are missing, Get coaching shows the two boxes first; the athlete can fill them or skip. If skipped, the coach works from power and HR and says that RPE was not given. With no HR and no RPE, the activity counts only by its duration, and the coach says so.

**What the coach gets and does:** today's TRIMP, the last 6 weeks of daily fitness, fatigue and form, and week-on-week load. It reads them as trends against the athlete's own history. The published form and ramp-rate bands are on the TSS scale, so it never quotes them for TRIMP. No load ratio predicts injury (Impellizzeri 2020), so it never warns on one.

## 5. Efforts: what was ridden, wherever it was ridden

**What they tell the coach:** every hard or steady piece of work in the ride, on climbs, false flats or the flat, including hill repeats on a low gradient and intervals that never touch a ClimbPro climb.

The app finds efforts from power and heart rate, not from terrain. Terrain is then attached to each effort. Six detectors run on every ride:

| Detector | What it finds | Method |
| --- | --- | --- |
| Best efforts | Best 5 s, 1, 3, 5, 7, 12, 20 and 60 min | Highest average power over each duration. 5 s, 1 and 5 min are Coggan's power-profile points; 3, 7 and 12 min feed CP; 20 and 60 min feed FTP |
| Sustained and maximal efforts | Any hard effort of 1 minute or more, at any steady power | GoldenCheetah's method: for each duration t the CP model gives the most the athlete could hold, W′/t + CP. A stretch whose average reaches 100% of that is **maximal**; 85% or more is **sustained**. Search runs from the longest duration down, taking the longest qualifying stretch first so efforts don't overlap. The 1-minute floor is a **Choice** (v1's), matching Allen's match below |
| Matches | Short surges above threshold | Hunter Allen's definition: at least 20% over FTP for at least 1 minute. Each match also shows how much W′ it spent (section 7) |
| Steady blocks | Long steady riding at one intensity | 30-second centred power held in one band: Power Z2 (55-75%), tempo (76-87%), sweet spot (88-94%, TrainerRoad's definition), threshold (95-105%). The block ends when power leaves the band for more than 30 s. Minimum lengths: Z2 10 min, tempo and sweet spot 3 min, threshold 5 min. Band edges below sweet spot and the lengths are v1's **Choices** |
| Sprints | Short all-out bursts | 5-30 s at 200% of FTP or more, 5 s gap allowed. v1's **Choice**: Coggan gives level 7 no % range |
| Laps and workout steps | The athlete's or workout's own intervals | From the FIT file as recorded |

**Repeats.** Efforts of the same kind and power zone with easier riding between them are grouped as a set when their lengths are within 25% of each other: "5 × 4 min sustained, Power Z5, 3 min easy between". **Choice:** the 25% is v1's rule; no published tolerance exists. The coach sees each repeat's duration and power and judges the set. This is how hill repeats on a 2% drag and flat intervals are both found.

**Ride label.** As v1 did, the app labels the ride from what it found: easy, endurance, tempo, sweet spot, threshold, VO2 max or anaerobic, or mixed. The athlete can change it; comparable rides are matched on it.

**Terrain on each effort.** Average gradient (rise ÷ distance over the effort, from smoothed altitude), metres climbed, and whether it was on a climb. Flat, false flat and climb are read by the coach from the gradient; no gradient threshold is needed to find the effort.

**Each effort carries:** start time and distance into the ride (so the athlete can find it in Garmin), duration, average power, NP, % of FTP and of CP, average and peak HR, cadence, gradient, W′ spent, and kJ done before it (for durability).

**Climbs.** Kept alongside efforts, because a named climb is useful to the athlete:

- From the Edge's ClimbPro record when the file has one. ClimbPro runs on every ride only with Mode set to Always on both Edges.
- Otherwise the app finds them itself with Garmin's published rule: at least 500 m, average at least 3%, climb score (grade × length) over 1,500, categorised on Garmin's scale (Cat 4 over 8,000, Cat 3 16,000, Cat 2 32,000, Cat 1 64,000, HC 80,000; Strava uses the same).
- Altitude is smoothed with a 3 m hysteresis before detection. **Choice:** GoldenCheetah uses 3 m for elevation gain; no published climb-smoothing method was found. D3 checks own climbs against ClimbPro on rides that have both.

**Ride timeline.** As v1 did, the whole ride is also cut into sections, so the coach can walk through it in order:

- Outdoors, by terrain: ClimbPro climbs first, then climbs and rises the app finds, descents, flat or rolling stretches, and stops. Elevation is read every 10 m of moving distance, with a 3 m turning-point rule. A climb outside ClimbPro is 20 m or more of gain at 3% or steeper, and a short rise is 10 m or more. Descents use the same rule downhill. These are v1's **Choices**: 3% is ClimbPro's floor, and no published rule exists for rises. They give the coach punchy short climbs that Garmin's 500 m rule skips.
- Indoors, by laps, or by workout steps when a workout was followed, otherwise by steady blocks.
- Each section carries its own time, distance, gradient, power, NP, HR (including HR at its start and end), cadence and the efforts inside it.
- Power and HR by third of the ride, or by hour from 3 hours, so a fade shows.

**What the coach gets and does:** the list of efforts, sets, climbs and best efforts above. It names each by time and distance into the ride, says what kind of work it was (for example "four sustained 6-minute efforts at 98% of FTP on a 2% drag"), compares sets with the last comparable ones, and uses maximal efforts as evidence for FTP and CP (section 10). It knows that best efforts from training rides often fall short of what the athlete could do (Pallarés 2022: only with races included did efforts of 5 minutes or more match a test), so a best effort shows what was ridden, not a limit, unless the athlete says it was all-out.

## 6. Aerobic efficiency

**What it tells the coach:** whether the athlete is getting fitter aerobically (more power for the same heart rate) and how well they hold steady work without heart rate drifting up.

**How the app works it out:**

| Figure | Method |
| --- | --- |
| Efficiency Factor (EF) | NP ÷ average HR, on aerobic steady-state work only (TrainingPeaks). The app works it out on each Power Z2 steady block of 20 minutes or more, not on the whole ride |
| Decoupling (Pw:HR) | EF of the block's first half against its second half: (first − second) ÷ first × 100. TrainingPeaks: under 5% shows good aerobic endurance; 5-10% moderate; over 10% the work was likely above the aerobic threshold. Needs at least 20 minutes |
| Heart rate at fixed power | Average HR in Power Z2 steady blocks at a similar power, plotted over weeks |
| EF trend | EF of qualifying blocks over the last 12 weeks, each dated, with temperature where recorded |

Only blocks that pass the steady-block rule in section 5 qualify, which keeps intervals, stops and climbs out. The 20-minute minimum is TrainingPeaks'.

**What the coach gets and does:** EF and decoupling for this ride's qualifying blocks, and the EF and fixed-power HR trend. It treats a change as real only when it persists over several rides: HR at a fixed submaximal load has a typical error of about 3% and a smallest worthwhile change of about 1% (Buchheit 2014, from a standard test; outdoor rides are noisier). It allows for heat and fatigue, which raise HR. Decoupling under 5% on a long ride is a success it names; repeated high decoupling on easy rides suggests the easy pace is too hard or base fitness is short. Friel uses decoupling under 5% on long steady rides as the sign that base work is done and build work can start; the coach uses it the same way in planning.

## 7. Critical power, W′ and W′ balance

**What they tell the coach:** CP is the highest power the athlete can sustain for a long time without running out; W′ is the fixed amount of work they can do above it. W′ balance shows, second by second, how much of that reserve is left in a ride.

**How the app works them out:**

- **From a CP test:** 3, 7 and 12-minute all-out efforts, 30 minutes easy between (Karsten 2015, within about 5% of lab values). Fit work = CP × time + W′ (a straight line through the three points); CP is the slope, W′ the intercept.
- **From rides:** the same fit on the best 3, 7 and 12-minute efforts of the last 90 days. **Choice:** 90 days, so enough hard rides are in it; each point shows its date. This is shown as "CP from rides" and never replaces a tested CP without the athlete's yes, because training-only best efforts often aren't maximal (Pallarés 2022).
- **W′ balance:** Skiba's model (Skiba 2012). Above CP, W′ is spent second by second. Below CP it refills exponentially with time constant tau = 546 × e^(−0.01 × DCP) + 316 seconds, where DCP is CP minus the average power below CP.
- **CP is not FTP.** In 17 cyclists their averages were close but individual differences ran from −19 to +33 W (Karsten 2021). The app keeps both and never enters CP as FTP.

- **Energy split:** time and kJ below and above FTP, kJ above CP, and the most W′ used, as v1 did. v1 refilled W′ with the simpler differential form (rate (CP − power) ÷ W′). D3 picks one form and checks it on real rides.

**What the coach gets and does:** CP and W′ in force, CP from rides with dates, the lowest W′ balance in the ride and when, and W′ spent per effort. It uses them to say how deep a set went ("you emptied about 80% of W′ in the last repeat"), to judge pacing, and as the base for durability.

## 8. Durability

**What it tells the coach:** how much of the athlete's power is left late in a long ride. Durability is "the resilience to the deterioration of physiological variables and performance during or following prolonged exercise" (Hunter, Maunder and colleagues 2025).

**What the research shows:** CP falls on average about 10% after prolonged work, ranging from 1% to 31% between riders. After about 4 hours, 20-minute power fell about 3% and 6-minute power about 10%. Hard prior work costs more than easy work: after about 2,000 kJ, high-intensity prior work lowered W′ and short-duration power while low-intensity work of the same amount did not (Spragg 2024). Standardising by work done is an "attractive candidate", but the intensity of that work matters.

**How the app works it out:**

- Best 5 and 20-minute power after 10, 20, 30 and 40 kJ/kg of work already done in the ride. **Choice:** v1's levels; the research standardises on work done, and these steps cover rides from about 1 to 5 hours.
- Each is shown as a % of the athlete's fresh best for that duration over the same 90 days.
- For each, the kJ/kg of prior work done **above CP**, because intensity of prior work matters as much as amount.
- **Last-hour durability** on rides of 3 hours or more, as v1 did. The reference is the median heart rate of minutes 15 to 75. Then compare the median power of the minutes within 4 bpm of that heart rate early (minutes 15 to 75) and in the last hour. The 4 bpm band and the minute windows are v1's **Choices**.
- Decoupling (section 6) on long rides as a second, aerobic sign.

**What the coach gets and does:** durability figures for this ride and their trend over long rides. It reads them per athlete, since spread between riders is large. It names a success when late-ride power holds better than before, links poor durability to the hard work done earlier in the ride, and suggests long steady rides and late-ride efforts when durability is a goal. It suggests testing fresh and after accumulated work when the athlete wants a direct measure, as the research does.

## 9. Morning readings

**What they tell the coach:** how recovered the athlete is today.

**How the app works them out:** today's resting HR, HRV and sleep hours from Garmin beside the athlete's own 7-day average (needing 3 readings). Recovery markers as v1: for HRV and resting HR, the 7-day average (at least 5 readings) against the 20th to 80th percentile of the 28 readings before that week (at least 20). The marker comes on when the average is outside that range (HRV below, resting HR above) on 3 days running. Sleep hours work the same way. The windows are v1's **Choices**. For resting HR, Buchheit gives a smallest worthwhile change of about 2%; a single morning varies about 10%. Sleep uses the same display; no source on sleep baselines was opened, so it is a **Choice**. A day Garmin has no data for stays blank.

**What the coach gets and does:** the last 14 mornings against normal. It looks for a trend over several days before acting, and never acts on one morning.

## 10. FTP and max HR: tests and suggestions

**What they tell the coach:** when the numbers every other figure rests on need checking.

**Tests the coach can offer:**

| Test | Protocol | Result |
| --- | --- | --- |
| 20-minute (default) | Warm-up, then one 20-minute steady all-out effort | FTP = 95% of average power (Coggan and Allen) |
| 8-minute | Two 8-minute all-out efforts, 10 min easy between | FTP = 90% of the higher (CTS) |
| Ramp | Steps rising each minute to exhaustion; a smart trainer helps but is not needed | FTP = 75% of best 1-minute power (TrainerRoad). Also gives a max HR |
| Critical power | 3, 7 and 12 minutes all-out, 30 min between | CP and W′ (section 7), not FTP |
| Progression | 5-10 min at 92-97% of a target FTP, then hold 100% as long as possible | Empirical Cycling's method; average of the whole test |

The 20-minute test is the default: one effort, no trainer needed, and the best studied (bias 1.4% ± 9.2% against lactate steady state, Borszcz 2019). The athlete keeps one FTP method, because each gives a slightly different number.

**When the coach suggests a new FTP or a test:**

1. IF above 1.05 for a ride or part of about 60 minutes: Coggan says this "is often a sign" FTP is set too low.
2. A ride's best 20 minutes at 95% is at least 3% above the current FTP (v1's rule). The coach asks whether it was all-out and steady; if the athlete confirms, 95% of it is a test result.
3. Maximal efforts (section 5) or CP from rides well above what the current FTP predicts: a reason to suggest a test, never a new FTP on their own.
4. After a long break or illness: suggest a test. Detraining costs about 4% of VO2 max within a month off and about 9% beyond (Zheng 2022). FTP is never lowered from ordinary rides, because an easy ride proves nothing about the limit.

**Max HR.** Measured, never from age: 220 − age can miss an individual by 7-12 bpm (Lach 2021). Hard training or racing often records a higher HR than a lab test (Semin 2008), so a ride whose highest 5-second average HR is above the current max is a reason to suggest raising it. As in v1, only chest-strap heart rate counts; wrist heart rate and 1-second spikes don't. The athlete confirms it was a real effort, not a sensor fault; no published spike rule for 1-second data was found, so the 5-second average is a **Choice**. Max HR is never lowered from rides.

**What the coach gets and does:** the current values with their dates and method, the signals above when they fire, and it suggests; the athlete accepts or declines, and nothing changes by itself.

## 11. Planning (release 2.2)

**What it tells the coach:** how to build the athlete's season and weeks.

| Part of the plan | Method the coach follows | From |
| --- | --- | --- |
| Season phases | Transition 1-6 weeks, preparation 3-4, base 8-12, build 6-8, peak 1-2, race 1-3, counted back from the goal | Friel's method (TrainingPeaks annual plan guide) |
| Moving from base to build | Decoupling under 5% on long steady rides | Friel (section 6) |
| Intensity mix | Mostly low intensity (over 70% in most studies), some threshold, some high; pyramidal for recreational riders, polarised also valid | Stöggl and Sperlich 2015; Rosenblat 2025; Oliveira 2024 |
| Block or traditional periodisation | Either: equal results when load is matched | Almquist 2022 |
| Easier weeks | Two or three weeks of build, then an easier week; chosen by how the athlete recovers, never by age | Annual plan guide |
| Load increase | Gradual, judged by week-on-week change in the athlete's own load and response. Friel's 5-8 CTL points a week are on the TSS scale, so not used on TRIMP | Friel; Impellizzeri 2020 |
| Taper | About 2 weeks, volume cut 41-60%, intensity and frequency kept | Bosquet 2007; Wang 2023 (8-14 days best, pooled across endurance sports) |
| After a break | Rebuild from the lower level; some riding during a break limits the loss | Zheng 2022 |
| Next session from the last | Not found as a published rule. The coach proposes a progression (more time in the zone, or more repeats), explains why, and the athlete decides | |

**How the coach coaches:** autonomy-supportive. It gives the reason for each piece of advice, offers choices, and acknowledges the athlete's view (across 131 samples this went with stronger self-driven motivation, Mossman 2022).

## 12. What the coach is sent

The app does all the working out in Python when an activity arrives and stores the result as one compact bundle per activity (as v1's coach package did). The coach never reads raw records. Stored bundles are what past rides are compared from, so nothing is recomputed. Every Get coaching call sends the Coaching methods tab first, then the athlete's coach settings, then this package.

**Coach settings**, as v1 had them, set by each athlete: how much it asks and suggests (reviews only, questions, or suggestions), how much detail it gives (brief, standard or full), and how much encouragement (measured, moderate or plenty). Full notes go to rides, runs, hikes, and walks of 6 km or 90 minutes; other activities get a short note. Everything is computed by the app; the coach never estimates a missing figure and says when one is missing.

1. The athlete: values in force (FTP, max HR, weight, CP, W′, each with date and method), goals and context from onboarding.
2. This activity: sport, indoor or outdoor and trainer mode, duration, moving and work time, distance, ascent, cadence, ride figures (section 2), power zones including time coasting at 0 W, HR zones, TRIMP, RPE, feel and notes or that they are missing. Runs carry pace and running dynamics, and strength sessions their sets, as recorded.
3. Efforts, sets, climbs, best efforts, W′ balance low point (sections 5 and 7).
4. Aerobic efficiency and durability for this ride, and their trends (sections 6 and 8).
5. Fitness, fatigue and form for 6 weeks, and week-on-week load (section 4).
6. The last 14 mornings against normal (section 9).
7. Recent comparable activities: same sport, indoor and outdoor kept apart, the same ride label, the 5 most recent at least 90% as long (v1's **Choices**). Plus the last 3 rides of the same structured workout, by name.
8. The athlete's data profile (section 13) and the workout execution score (section 14) when the ride followed a workout.
9. Any FTP, CP or max HR signal or coach flag that fired (sections 10 and 15).
10. Recent coach notes, in short, and open flags.
11. The current plan and this week's sessions (from 2.2).

The note then covers: how the activity went, how it compares with the comparable ones, what it does to the plan, what is improving or slipping (efficiency, durability, best efforts, CP), and what to do next.

## 13. Athlete data profile

**What it tells the coach:** who this athlete is as a rider right now, without re-reading every ride.

**How the app works it out:** worked out in Python after every sync and stored, as v1 did. It has nine parts:

1. **Records:** best power at 5 s, 15 s, 30 s, 1, 3, 5, 7, 10, 12, 20 and 60 min, and 2, 4 and 6 h. Each one is dated, for all time, 90 days and 6 weeks, and never extrapolated.
2. **Coverage:** durations with no real effort on record, so the coach says so instead of guessing. Up to 60 minutes, a record counts as real when at least half of it falls inside an effort the app found, or the ride was a test of that length.
3. **Typical rides** per ride label, indoor and outdoor apart, over the last 6 weeks: duration, NP, IF, average HR, cadence and rides per week.
4. **Aerobic efficiency and durability trends** (sections 6 and 8): the last 6 weeks against the 6 before, with how many rides were indoors, because indoor heart rate runs higher from heat.
5. **Capacity:** FTP, CP and W′ with their dates and methods.
6. **Load:** weekly hours and TRIMP by activity type; fitness, fatigue and form.
7. **Recovery norms:** the usual range for resting HR, HRV and sleep hours (section 9).
8. **Technique** on rides with Garmin Rally pedals: cadence, left/right balance, platform centre offset and time standing. Compared once there are 5 rides.
9. **Cycling VO2 max:** VO2 max (ml/kg/min) = 16.6 + 8.87 × best 5-minute power in W/kg (Sitko 2021, 46 road cyclists, R² about 0.61-0.77), from the best 5 minutes in the last 42 days, as v1 did. It is an estimate from a field effort, and the coach says so.

**What the coach gets and does:** the whole profile with every call. It uses records and coverage to judge a best effort, typical rides to say whether this ride was normal for its type, and the trends to name what is improving or slipping.

## 14. Workout execution

**What it tells the coach:** how well a structured workout was ridden.

**How the app works it out**, as v1 did, from the FIT file's workout steps:

- Only active and interval steps count; warm-up, cool-down, rest and recovery are left out.
- Each step's score is the share of its seconds, after a spin-up allowance, with 3-second power (or HR) inside the step's target. The workout's score is the steps' scores weighted by time.
- Targets are read the way Garmin's workout format writes them: % of FTP, watts, % of max HR, bpm or a zone, using the app's zones for that day.
- Bands as Garmin's execution score: Good 67-100%, Average 34-66%, Low 0-33%.
- ERG rides get no score, because the trainer holds the power. Instead they get completion: time ridden on workout steps against the planned time.

**What the coach gets and does:** the score per step and for the workout, and completion for ERG rides. It names steps that were missed, links them to fatigue, pacing or a target that was too hard, and uses them when proposing the next session.

## 15. Coach flags

**What it tells the coach:** something in the stored figures needs the athlete's attention, even with no new ride.

**How the app works it out:** Python decides when a flag is due, from stored figures only, as v1 did. The coach only words it: what was found and one thing to consider. The rules, in priority order, are all v1's **Choices** unless a source is named:

1. **Recovery:** HRV low or resting HR high today, plus a second sign: 7-day load at 1.5 times usual or more, RPE 2 or more above usual for that ride type in the last 3 days, or Weak or Very weak feel in the last 3 days.
2. **FTP retest:** 2 of 3 signs over the last 3 weeks against the 6 before: watts at a set HR 3% or more down; RPE up 1 or more for the same ride type and intensity; power steps from 91% of FTP under 70% in range on 2 workouts.
3. **FTP raise and 4. max HR raise:** the signals in section 10.
5. **Load level:** 7-day load at 90% or more of the athlete's own peak before past breaks they marked. Needs 2 marked breaks.
6. **Intensity mix:** the last 4 weeks don't fit the mix the athlete chose (pyramidal, polarised or threshold). Needs 4 weeks and 8 activities.
7. **Fitness:** aerobic efficiency up, or down on every day for 3 weeks.
8. **Sleep:** 7-day average below the athlete's usual range on 3 days running.
9. **Weight:** outside the usual range on the same side 3 days running and at least 1% away.

Limits, also v1's: at most one new flag a week (recovery and suggestions exempt), no repeat while open, none for 6 weeks after "not relevant", and after "noted" only once the figure has moved a full threshold further.

**What the coach gets and does:** a flag package with the figures behind it. It words the flag on Home in two or three lines.

## 16. Training trends and checks

**What they tell the coach:** where the athlete is going over weeks, and whether a ride was what its label says.

**How the app works them out**, worked out daily and stored, as v1 did. All thresholds are v1's **Choices**, agreed with JP in v1 unless a source is named:

- **Watts at a set heart rate:** the set HR is the middle of HR Z2 from max HR (the athlete can override it). Watts = the median power of endurance-ride minutes within 4 bpm of it over the last 4 weeks. It needs 5 rides.
- **Fitness line:** the % change of EF and of watts at set HR from the athlete's baseline, averaged. The baseline is the first 6 weeks of endurance rides, counted from their first ride or from the end of their last training break, and needs 5 rides. It shows green or red only when the line has moved more than 3% from a week before and the last two endurance rides agree; otherwise grey.
- **Load against usual:** 7-day TRIMP against the average week of the 6 weeks before.
- **Intensity mix:** time in three bands (Power Z1-2, Z3-4, Z5 and up, or HR zones without power) over 7 days, 4 and 6 weeks. These are checked against the mix the athlete chose: pyramidal (low 65-85%, middle 12-28%, high 3-10%), polarised (72-85, 0-10, 10-20) or threshold (40-60, 35-55, 0-12). A week counts as shifted when a band moved 1.5 points from its 4-week share.
- **Training breaks:** 14 days or more with no activity, or a run of days with 7-day load under half the usual. The coach asks the athlete what the break was.
- **Tag check:** an easy or endurance ride with 20 minutes or more of both HR and power fails when the share of time HR spent in Z3 and up is 35 points or more over power's. The athlete can change the label, mark it an off day, or keep the label. Off days and open checks are left out of aerobic figures, durability, typical rides and comparisons, but still count in load, intensity mix, records and FTP evidence.
- **Test labels:** labelling a ride "20-minute test" sets FTP to 95% of its best 20 minutes from that day (after the athlete confirms), even if lower; a "5-minute test" sets the 5-minute baseline. A manual lap of about the test's length is shown alongside.

**What the coach gets and does:** all of these in the data profile and the flags. It uses the fitness line and intensity mix to judge whether the plan is working, and asks about breaks and failed tag checks instead of guessing.

## 17. How ride data is prepared

Pauses come only from the device's timer events. Between records the last value carries on, because smart recording writes only on change. A missing field is no data, never zero. A window average counts only when at least half its seconds have data. These are v1's rules, agreed with JP, and every figure above is worked out from that series.

## For JP to decide: v1 parts that clash with earlier decisions

1. **Body Battery and Sleep Score** were in v1's recovery norms. They are Garmin's own estimates, which the brief excludes. Proposed: leave them out and keep sleep hours.
2. **Estimated FTP tile** (95% of the best 20 minutes in 6 weeks) was on v1's Home. D2 treats that figure as a reason to suggest a test, never as an FTP (Pallarés 2022). Proposed: show it labelled "from rides" next to the real FTP, not instead of it.

## Open points

None blocks D3. None is filled with an invented number.

1. Power zone 6/7 edge: no published %; zone 7 not shown until one is found.
2. Start value of fitness and fatigue for a new athlete: none published. The history fetched at onboarding lets them settle; Home says when they are still settling.
3. Load for activities without heart rate: session RPE is shown beside load, not added, until a source says how to combine them.
4. Women's TRIMP constant: peer-reviewed A = 0.86 is used; one 2025 preprint gives 0.64.
5. Durability kJ/kg steps and the 90-day windows are Choices; D3 checks them on JP's and Sofia's real rides.
6. Own climb smoothing: checked against ClimbPro in D3.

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

## Sources

**NP, IF, TSS, VI, pauses:** [Coggan, NP, IF and TSS](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/); [TrainingPeaks Help, TSS](https://help.trainingpeaks.com/hc/en-us/articles/204071944); [VI](https://help.trainingpeaks.com/hc/en-us/articles/204071734-Variability-Index-VI); [Garmin Connect vs TrainingPeaks](https://help.trainingpeaks.com/hc/en-us/articles/204070234-Why-is-there-a-difference-in-my-data-between-Garmin-Connect-and-TrainingPeaks); [intervals.icu, normalised watts](https://forum.intervals.icu/t/normalised-watts-weighted-average-power/7464).

**Zones:** [Coggan, power levels](https://www.trainingpeaks.com/learn/articles/power-training-levels/); [Garmin Edge 1030, HR zones](https://www8.garmin.com/manuals/webhelp/edge1030/EN-US/GUID-A8716C0B-B267-4C42-B45F-B9C7928BCA19.html); [Meixner 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/); [Stöggl and Sperlich 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/).

**Load:** [Cejuela Anta and Esteve-Lanao 2011, TRIMP](https://www.redalyc.org/pdf/3010/301023466003.pdf); [Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188); [TrainingPeaks, Fitness CTL](https://help.trainingpeaks.com/hc/en-us/articles/204071884-Fitness-CTL); [Performance Management Chart](https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/); [TSS vs hrTSS](https://www.trainingpeaks.com/learn/articles/training-with-tss-vs-hrtss-whats-the-difference/); [Haddad 2017, session RPE](https://pmc.ncbi.nlm.nih.gov/articles/PMC5673663/); [Impellizzeri 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938).

**Efforts and climbs:** [Liversedge, GoldenCheetah interval detection and W′bal](https://markliversedge.blogspot.com/); [Allen, What is a match (TrainingPeaks)](https://www.trainingpeaks.com/blog/what-is-a-match/); [TrainerRoad, sweet spot](https://www.trainerroad.com/sweet-spot-training); [Coggan, power profiling](https://www.trainingpeaks.com/learn/articles/power-profiling/); [Pallarés 2022](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4); [Garmin Edge 840, ClimbPro](https://www8.garmin.com/manuals/webhelp/GUID-16B12CFE-F96E-4DE9-9F5F-8C4A5936D3B9/EN-US/GUID-EBAEC138-B55A-4730-8C10-DF21A40302A9.html); [Edge 1040, climb categories](https://www8.garmin.com/manuals/webhelp/GUID-0083D0A0-EA6E-41F0-8207-3F1498875E61/EN-GB/GUID-913F9C1F-7348-4BEB-8382-6699DB1E3DE3.html); [Strava, climb categories](https://support.strava.com/en-us/articles/15402015-how-does-strava-categorize-climbs).

**Aerobic efficiency:** [TrainingPeaks Help, Efficiency Factor and decoupling](https://help.trainingpeaks.com/hc/en-us/articles/204071724-Aerobic-Decoupling-and-Efficiency-Factor); [Friel, aerobic decoupling (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/aerobic-endurance-and-decoupling/); [Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188).

**CP, W′ and durability:** [Karsten 2015, CP field testing](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/); [Karsten 2021, CP vs FTP](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862708); Skiba et al. 2012, Med Sci Sports Exerc 44(8), W′ balance; [Hunter, Maunder et al. 2025, Exp Physiol, durability](https://openrepository.aut.ac.nz/items/e4ed557d-8c56-44ba-9eac-520fc0ae1aae); Spragg et al. 2024, prior work intensity and the power-duration curve.

**FTP and max HR:** [Carmichael, FTP tests](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/); [TrainerRoad, ramp test](https://support.trainerroad.com/hc/en-us/articles/360003910912-How-to-Test-With-the-Ramp-Test); [Moore, FTP protocols](https://www.trainingpeaks.com/blog/the-physiology-of-ftp-and-new-testing-protocols/); [Borszcz 2019](https://pubmed.ncbi.nlm.nih.gov/30676826/); [Zheng 2022, detraining](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/); [Lach 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801); [Semin 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761916).

**Planning and coaching style:** [Rowe, annual plan guide](https://www.trainingpeaks.com/learn/articles/the-comprehensive-guide-to-creating-an-annual-training-plan/); [Friel, ramp rate](https://www.trainingpeaks.com/learn/articles/why-ramp-rate-is-an-important-training-metric/); [Oliveira 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428); [Rosenblat 2025](https://www.stir.ac.uk/research/hub/publication/2095779); [Almquist 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8921659); [Bosquet 2007](https://pubmed.ncbi.nlm.nih.gov/17762369/); [Wang 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10171681/); [Mossman 2022](https://selfdeterminationtheory.org/wp-content/uploads/2022/02/InPress_MossmanSlempEtAl_Autonomy.pdf).
