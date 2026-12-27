# CycloTron Coach coaching methodology (D2)

Dec 10, 2026 · @JP

This is the method the app computes and the coach coaches from. v1's exact working (every rule, threshold and named constant, read from the code) is in the annex `v1-rules-carried.md`; D3 builds all of it unless that annex's Part B lists a deliberate change. v1's code is the reference implementation: D3 ports v1's tests and adds one for each edge case in the annex's Part E. For every figure it says three things: what it tells the coach, exactly how the app works it out, and what the coach is given and does with it. The text the coach is actually sent is the Coaching methods tab; section 12 lists the package it gets with each activity.

Where a published method gives a number, the number is used as published. Where none does and we still need one, it is marked **Choice** with the reason. Where nothing was found, it says **Not found** and the app does not make a number up. Sources are listed once, at the end.

In code all of this is one module, the sports-science module: pure formulas, no database or screen code, used by other modules only through its one small interface file (D3 defines it). Garmin's own estimates (FTP, max HR, VO2 max, Training Status, Training Effect, Body Battery, Sleep Score, stress) are never used.

## 1. Inputs

Every activity is worked out with the athlete's values **in force on that day**: FTP, max HR, weight, CP and W′. A change applies from its date only, so old activities never move. As v1: rides before the first FTP, max HR or CP entry use that first entry; weight is never filled backwards, so a ride before the first weight has no W/kg.

| Input | Where it comes from |
| --- | --- |
| FTP, max HR | Onboarding form, then tests and changes the athlete accepts (section 10). No FTP: no efforts, power zones, IF or TSS until one is set, as v1 |
| Weight | Garmin Connect weigh-ins only (scale or typed in Connect, imported automatically); each day's last weigh-in counts. No weight is typed in the app (JP, 10 Dec). Before the first weigh-in, W/kg, cycling VO2 max, durability in kJ/kg and the weight flag show "no weight from Garmin" |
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
| Normalised Power (NP) | 30-second rolling average of power, each value to the 4th power, mean of those, 4th root. Only for a ride or part of 30 s or more (v1's rule). The app computes NP itself from the recorded power (JP's decision; v1 used Garmin's) |
| Intensity Factor (IF) | NP ÷ FTP |
| TSS | seconds × NP × IF ÷ (FTP × 3600) × 100, which is hours × IF² × 100. One hour at FTP = 100 |
| Variability Index (VI) | NP ÷ average power |
| Work | Sum of power, in kJ |
| Pauses | The 30-second average runs over the whole 1-second stream; only moving seconds go into the final mean (intervals.icu's method, the only published one that handles auto-pause). Zeros while moving (coasting) count, as TrainingPeaks does. TSS uses timer time |

**What the coach gets and does:** NP, IF, TSS, VI and kJ for the ride and for each effort and lap. It reads a single ride's TSS with Coggan's guide: under 150 usually recovered next day; 150-300 gone by the second day; 300-450 some fatigue after two days; over 450 several days. VI tells it whether the ride was steady (TrainingPeaks: 1.00-1.02 for steady endurance, 1.20-1.35 for a hilly race). It knows IF and TSS are only as right as the FTP, which is why FTP suggestions exist.

## 3. Zones and time in zones

**What they tell the coach:** where the ride's time was spent.

**How the app works them out:** time in each zone from 1-second records.

| Power zone (Coggan) | % of FTP | HR zone (Seiler / Olympiatoppen) | % of max HR |
| --- | --- | --- | --- |
| 1 Active recovery | under 55 | 1 Recovery | 55-72 |
| 2 Endurance | 55-75 | 2 Endurance | 72-82 |
| 3 Tempo | 75-90 | 3 Tempo | 82-87 |
| 4 Threshold | 90-105 | 4 Threshold | 87-92 |
| 5 VO2 max | 105-120 | 5 VO2 max | 92-100 |
| 6 Anaerobic | 120 to under 150 | Below Z1 | under 55 |
| 7 Neuromuscular | 150 and over | Above max | over max HR |
| Coasting | 0 W or less | | |

Power zones are Garmin Connect's seven-zone model on % of FTP (starts at 55, 75, 90, 105, 120 and 150%), with Coggan's level names, exactly as v1 had them; v1 recorded these edges from Garmin Connect's own activity page. Coggan gives level 7 no % range; Garmin's 150% is used, as v1 did. HR zones use the Olympiatoppen 5-zone % max HR intensity scale (55, 72, 82, 87 and 92% of max HR), replacing Garmin's default 10%-step model (50, 60, 70, 80 and 90%). Seiler 2010 (IJSPP, Table 1) publishes the same four upper cutoffs (72, 82, 87 and 92%) with a 60% Z1 floor for elite athletes; Olympiatoppen's 55% floor is used so easy spins and walks stay inside Z1 rather than below it. Cycling/endurance names (Recovery, Endurance, Tempo, Threshold, VO2 Max) are used in place of Garmin's defaults. Edges are worked out rounded half-up to whole watts or bpm, and a reading exactly on an edge goes in the higher zone. Athletes can enter these power and custom HR % cutoffs into Garmin Connect so watch and app agree.

**What the coach gets and does:** minutes in each power zone and each HR zone. It always names the system: Power Z2 or HR Z2, never just Z2 or Garmin Z2. It treats HR zones as approximate, because the same % of max HR means different things for different riders (Meixner 2025), and knows that the research "zone 2" sits between the two lactate thresholds and is not HR Z2.

## 4. Load, fitness, fatigue and form

**What they tell the coach:** how much training has built up, how tired the athlete is now, and how fresh they are for the next hard day. Other sports count here too.

**TRIMP (load per activity).** Every activity with heart rate gets Banister's TRIMP, summed second by second:

TRIMP = Σ (1/60) × ΔHR × A × e^(B × ΔHR), with ΔHR = (HR − resting HR) ÷ (max HR − resting HR), clamped to 0-1.

Men A = 0.64, B = 1.92; women A = 0.86, B = 1.67 (Cejuela Anta and Esteve-Lanao 2011). Summing per second instead of using one average HR is a **Choice** kept from v1: it counts the hard parts an average hides.

Resting HR = the mean of Garmin's resting HR over the 7 days ending on the activity's day, needing at least 3 readings. One morning is too noisy (typical error about 10%; Buchheit 2014 says average at least 3-4 days). The 7-day window is a **Choice** in line with that. With fewer than 3 readings, TRIMP waits and shows as missing, never as zero. Once worked out, an activity's TRIMP and the resting HR it used are stored and never change, as v1 locked them (later readings don't move old activities). No sex set: TRIMP stays blank, as v1. Seconds with no HR are skipped.

**Fitness, fatigue, form.** TrainingPeaks' model, run on daily TRIMP:

- Fitness today = fitness yesterday + (load today − fitness yesterday) ÷ 42
- Fatigue: the same with 7
- Form today = fitness yesterday − fatigue yesterday

**Choice:** run them on TRIMP, not TSS, because every activity with heart rate has TRIMP, power meter or not, so runs and hikes count. The cost is that heart rate lags short hard intervals, so TRIMP undercounts them; the coach is told this. TSS stays a per-ride figure. The two are never added together.

**Activities without heart rate.** Session RPE = RPE (1-10, as v1's box) × minutes (Haddad 2017). It is a different scale, so it is shown beside load and not added to it.

**RPE and feel.** Taken from the FIT file when the Edge recorded them (Garmin stores RPE × 10 and feel as 0-100 in five steps: Very weak 0, Weak 25, Normal 50, Strong 75, Very strong 100). A typed value never overwrites what the Edge recorded. When they are missing, Get coaching shows the two boxes first; the athlete can fill them or skip. If skipped, the coach works from power and HR and says that RPE was not given. With no HR and no RPE, the activity counts only by its duration, and the coach says so.

**What the coach gets and does:** today's TRIMP, the last 6 weeks of daily fitness, fatigue and form, and week-on-week load. It reads them as trends against the athlete's own history. The published form and ramp-rate bands are on the TSS scale, so it never quotes them for TRIMP. No load ratio predicts injury (Impellizzeri 2020), so it never warns on one.

## 5. Efforts: what was ridden, wherever it was ridden

**What they tell the coach:** every hard or steady piece of work in the ride, on climbs, false flats or the flat, including hill repeats on a low gradient and intervals that never touch a ClimbPro climb.

The app finds efforts from power and heart rate, not from terrain. Terrain is then attached to each effort. v1's three detectors run unchanged and still decide the ride label; v2 adds the CP-model efforts and matches on top. Every detector needs an FTP for the day:

| Detector | What it finds | Method |
| --- | --- | --- |
| Best efforts | Best 1, 2, 5, 10, 15, 20 and 30 s; 1, 2, 3, 5, 7, 10, 12, 20, 30 and 60 min; 2, 4, 5 and 6 h | Highest average power over each duration: v1's 18 durations plus 3, 7 and 12 min, one list used everywhere (profile, Home, records). 5 s, 1 and 5 min are Coggan's power-profile points; 3, 7 and 12 min feed CP; 20 and 60 min feed FTP |
| Hard efforts (v1) | Threshold, VO2 max and anaerobic work | 30-second power at 95% of FTP or more for 60 s or more, gaps under 20 s joined. Named by the unrounded average: over 120% anaerobic, over 105% VO2 max, otherwise threshold |
| Tempo and sweet spot blocks (v1) | Sustained sub-threshold work | 60-second power at 76% of FTP or more and under 95%, for 3 min or more, outside hard efforts, gaps under 30 s joined, cut where a hard effort starts and dropped if the average falls under 76%; sweet spot when the average is 88% or more (TrainerRoad), otherwise tempo |
| Sustained and maximal efforts | Any hard effort of 1 minute or more, at any steady power | GoldenCheetah's method: for each duration t the CP model gives the most the athlete could hold, W′/t + CP. A stretch whose average reaches 100% of that is **maximal**; 85% or more is **sustained**. Search runs from the longest duration down, taking the longest qualifying stretch first so efforts don't overlap. The 1-minute floor is a **Choice** (v1's), matching Allen's match below |
| Matches | Short surges above threshold | Hunter Allen's definition: at least 20% over FTP for at least 1 minute. Each match also shows how much W′ it spent (section 7) |
| Steady blocks (v1) | Long steady riding where heart rate settles | 30-second centred power held in one of two bands: Power Z2, or 76-105% of FTP. A block ends when power leaves its band for more than 30 s. Power and HR are averaged from minute 2 to the end (so HR has settled), and HR must be present for 90% of that time, so rides without HR have none. A 76-105% block is named by that unrounded average: sweet spot 88 to 94% (both ends included), threshold 95% or more, otherwise tempo (so just over 94% to under 95% is tempo); a quality block whose measured average is under 76% or over 105% is dropped. Minimum lengths: Z2 10 min, tempo and sweet spot 3 min, threshold 5 min. Each block stores watts per beat (average power ÷ average HR). v1's **Choices** |
| Sprints (v1) | Short all-out bursts | 5-second power at 200% of FTP or more, 5-30 s long, gaps under 5 s joined, never on seconds another effort already took. v1's **Choice** |
| Laps and workout steps | The athlete's or workout's own intervals | From the FIT file as recorded |

**Repeats.** Efforts of the same kind and power zone with easier riding between them are grouped as a set when every length is within 25% of the set's median length, or within 30 s for short efforts (v1: max(30 s, 25%)): "5 × 4 min sustained, Power Z5, 3 min easy between". **Choice:** the 25% is v1's rule; no published tolerance exists. The coach sees each repeat's duration and power and judges the set. This is how hill repeats on a 2% drag and flat intervals are both found.

**Ride label.** As v1 did. First the app describes the rest of the ride (outside efforts, not coasting) by its most common 30-second power zone (HR zone without power): Easy (Z1), Steady Z2 or Tempo when one zone holds half the time or more, otherwise Mixed. Then it suggests a label by checking anaerobic, VO2 max, threshold, sweet spot and tempo in that order: a kind wins when it adds up to 1, 3, 5, 10 or 10 minutes respectively and has structure (one effort of 10 minutes or more, or two or more within 25% of their median length). When efforts other than sprints were found but none qualifies (too short in total or without structure), there is no suggestion, because the athlete knows what they were. Otherwise Easy or Endurance from the rest of the ride; sprints alone don't change that. This is the ride's **kind from the data** (easy, endurance, tempo, sweet spot, threshold, VO2 max, anaerobic, or mixed efforts); it is never typed by the athlete.

**What did you set out to do?** (Decided by JP, 11 Dec, replacing v1's athlete-chosen labels.) The athlete gives their intent, the one thing the data can't show: Unstructured, Easy, Steady, Hard, or Test, which opens the six tests of section 10 (20-minute, 5-minute, 8-minute, ramp, critical power, progression). It is optional; a ride matched to a planned workout (2.2) takes it from the plan. The coach reads the gap between intent and the kind from the data. Everything else that read v1's label now reads the kind from the data: the aerobic trends (rides whose kind is endurance), the heart-rate check, comparable rides and typical rides. The athlete never has to analyse their own ride.

**Terrain on each effort.** Average gradient (rise ÷ distance over the effort, from smoothed altitude), metres climbed, and whether it was on a climb. Flat, false flat and climb are read by the coach from the gradient; no gradient threshold is needed to find the effort.

**Each effort carries:** start time and distance into the ride (so the athlete can find it in Garmin), duration, average power, NP, % of FTP and of CP, average and peak HR, cadence, gradient, W′ spent, and kJ done before it (for durability).

**Climbs.** Kept alongside efforts, because a named climb is useful to the athlete:

- From the Edge's ClimbPro record when the file has one. ClimbPro runs on every ride only with Mode set to Always on both Edges.
- Otherwise the app finds them itself with D2's rule (500 m, 3%, score 1,500; the Garmin source is not yet checked): at least 500 m, average at least 3%, climb score (grade × length) over 1,500, categorised on Garmin's scale (Cat 4 over 8,000, Cat 3 16,000, Cat 2 32,000, Cat 1 64,000, HC 80,000; Strava uses the same).
- Altitude is smoothed with a 3 m hysteresis before detection. **Choice:** GoldenCheetah uses 3 m for elevation gain; no published climb-smoothing method was found. D3 checks own climbs against ClimbPro on rides that have both.

**Ride timeline.** As v1 did, the whole ride is also cut into sections, so the coach can walk through it in order:

- Outdoors, by terrain: ClimbPro climbs first, then climbs and rises the app finds, descents, flat or rolling stretches, and stops. Elevation is read every 10 m of moving distance, with a 3 m turning-point rule. A climb outside ClimbPro is 20 m or more of gain at 3% or steeper, and a short rise is 10 m or more. Descents use the same rule downhill. These are v1's **Choices**: 3% is ClimbPro's floor, and no published rule exists for rises. They give the coach punchy short climbs that Garmin's 500 m rule skips.
- Indoors or with no altitude: by laps (called steps when a workout was followed) when there is more than one; otherwise, for a ride with an FTP, by steady blocks with the stretches between them as "unsteady"; otherwise one section for the whole activity.
- Each section carries its own time, distance, gradient, power, NP (sections of 5 min or more), drift (cycling sections of 20 min or more), HR (including the mean of its first and last 10 s), cadence (zeros left out), peak 5 s power, speed, temperature, W/kg, power zone and the efforts inside it. Gradients steeper than 37.45% (the steepest road on record) are altitude noise and rejected; climbs are trimmed of flat ends. Exact rules: annex C.7.
- Runs, hikes and walks get the same timeline with pace (min/km) and steps per minute, as v1.
- Power and HR by third of the ride, or by hour from 3 hours, so a fade shows.

**What the coach gets and does:** the list of efforts, sets, climbs and best efforts above. It names each by time and distance into the ride, says what kind of work it was (for example "four sustained 6-minute efforts at 98% of FTP on a 2% drag"), compares sets with the last comparable ones, and uses maximal efforts as evidence for FTP and CP (section 10). It knows that best efforts from training rides often fall short of what the athlete could do (Pallarés 2022: only with races included did efforts of 5 minutes or more match a test), so a best effort shows what was ridden, not a limit, unless the athlete says it was all-out.

## 6. Aerobic efficiency

**What it tells the coach:** whether the athlete is getting fitter aerobically (more power for the same heart rate) and how well they hold steady work without heart rate drifting up.

**How the app works it out:**

| Figure | Method |
| --- | --- |
| Efficiency Factor (EF) | NP ÷ average HR (TrainingPeaks). Worked out for the whole ride, as v1 did, and marked "not a steady ride" when VI is above 1.1 (v1's rule). v2 adds EF on each Power Z2 steady block of 20 minutes or more, which is the cleaner figure because it holds only aerobic steady-state work |
| Decoupling (Pw:HR) | Whole ride (as v1, needs 20 minutes, same steady-ride mark) and each qualifying Z2 block: EF of the first half against the second half: (first − second) ÷ first × 100. TrainingPeaks: under 5% shows good aerobic endurance; 5-10% moderate; over 10% the work was likely above the aerobic threshold. Needs at least 20 minutes |
| Heart rate at fixed power | Average HR in Power Z2 steady blocks at a similar power, plotted over weeks |
| EF trend | EF of qualifying blocks over the last 12 weeks, each dated, with temperature where recorded |

Only blocks that pass the steady-block rule in section 5 qualify for the block figures, which keeps intervals, stops and climbs out. The 20-minute minimum is TrainingPeaks'. v1's fitness line (section 16) keeps using EF of whole steady rides (kind endurance from the data; v1 read the athlete's Endurance label); the block EF is shown beside it, not mixed into it.

**What the coach gets and does:** EF and decoupling for this ride's qualifying blocks, and the EF and fixed-power HR trend. It treats a change as real only when it persists over several rides: HR at a fixed submaximal load has a typical error of about 3% and a smallest worthwhile change of about 1% (Buchheit 2014, from a standard test; outdoor rides are noisier). It allows for heat and fatigue, which raise HR. Decoupling under 5% on a long ride is a success it names; repeated high decoupling on easy rides suggests the easy pace is too hard or base fitness is short. Friel uses decoupling under 5% on long steady rides as the sign that base work is done and build work can start; the coach uses it the same way in planning.

## 7. Critical power, W′ and W′ balance

**What they tell the coach:** CP is the highest power the athlete can sustain for a long time without running out; W′ is the fixed amount of work they can do above it. W′ balance shows, second by second, how much of that reserve is left in a ride.

**How the app works them out:**

- **From a CP test:** 3, 7 and 12-minute all-out efforts, 30 minutes easy between (Karsten 2015, within about 5% of lab values). Fit work = CP × time + W′ (a straight line through the three points); CP is the slope, W′ the intercept.
- **From the 5 and 20-minute tests (v1):** CP = (P20 × 1200 − P5 × 300) ÷ 900, W′ = (P5 − CP) × 300, kept as v1 had it, shown as "CP from 5 and 20-min tests".
- **From rides:** the same fit on the best 3, 7 and 12-minute efforts of the last 90 days. **Choice:** 90 days, so enough hard rides are in it; each point shows its date. This is shown as "CP from rides" and never replaces a tested CP without the athlete's yes, because training-only best efforts often aren't maximal (Pallarés 2022).
- **W′ balance:** Skiba's model (Skiba 2012). Above CP, W′ is spent second by second. Below CP it refills exponentially with time constant tau = 546 × e^(−0.01 × DCP) + 316 seconds, where DCP is CP minus the average power below CP.
- **CP is not FTP.** In 17 cyclists their averages were close but individual differences ran from −19 to +33 W (Karsten 2021). The app keeps both and never enters CP as FTP.

- **Energy split:** time and kJ below FTP and at or above it, share of work at or above FTP, kJ above CP, and the most W′ used, as v1 did. v1 refilled W′ with the simpler differential form (rate (CP − power) ÷ W′). D3 picks one form and checks it on real rides.

**What the coach gets and does:** CP and W′ in force, CP from rides with dates, the lowest W′ balance in the ride and when, and W′ spent per effort. It uses them to say how deep a set went ("you emptied about 80% of W′ in the last repeat"), to judge pacing, and as the base for durability.

## 8. Durability

**What it tells the coach:** how much of the athlete's power is left late in a long ride. Durability is "the resilience to the deterioration of physiological variables and performance during or following prolonged exercise" (Hunter, Maunder and colleagues 2025).

**What the research shows:** CP falls on average about 10% after prolonged work, ranging from 1% to 31% between riders. After about 4 hours, 20-minute power fell about 3% and 6-minute power about 10%. Hard prior work costs more than easy work: after about 2,000 kJ, high-intensity prior work lowered W′ and short-duration power while low-intensity work of the same amount did not (Spragg 2024). Standardising by work done is an "attractive candidate", but the intensity of that work matters.

**How the app works it out:**

- Best 5 and 20-minute power after 10, 15, 20, 30 and 40 kJ/kg of work already done in the ride. **Choice:** v1's levels (`10, 20, 30, 40`) plus `15 kJ/kg` (added 16 Dec 2026 on JP's yes: across 20 real rides in `docs/reports/real-ride-check.md`, 10 kJ/kg fired on 9, 20 on 1, 30 and 40 on none, and 15 fired on 4); the research standardises on work done, and these steps cover rides from about 1 to 5 hours.
- Each is shown as a % of the athlete's fresh best for that duration over the same 90 days.
- For each, the kJ/kg of prior work done **above CP**, because intensity of prior work matters as much as amount.
- **Last-hour durability** on rides of 3 hours or more, as v1 did. The reference is the median heart rate of minutes 15 to 75. Then compare the median power of the minutes within 4 bpm of that heart rate early (minutes 15 to 75) and in the last hour. Each window needs at least 5 such minutes, or there is no figure. Minutes are v1's HR minutes: whole 60-second blocks with at least 50 s of HR and 30 s of power. The 4 bpm band and the minute windows are v1's **Choices**.
- Decoupling (section 6) on long rides as a second, aerobic sign.

**What the coach gets and does:** durability figures for this ride and their trend over long rides. It reads them per athlete, since spread between riders is large. It names a success when late-ride power holds better than before, links poor durability to the hard work done earlier in the ride, and suggests long steady rides and late-ride efforts when durability is a goal. It suggests testing fresh and after accumulated work when the athlete wants a direct measure, as the research does.

## 9. Morning readings

**What they tell the coach:** how recovered the athlete is today.

**How the app works them out:** today's resting HR, HRV and sleep hours from Garmin beside the athlete's own 7-day average (needing 3 readings). Recovery markers as v1: for HRV and resting HR, the 7-day average (at least 5 readings) against the 20th to 80th percentile of the readings in the 28 days before that week (at least 20). The marker comes on when the average is outside that range (HRV below, resting HR above) on 3 days running. Sleep hours work the same way (at least 5 nights in the week and 20 in the 28 days). Weight too, from weigh-ins: at least 3 in the week and 8 in the 28 days, the usual is their median, and the marker needs the same side 3 days running and at least 1% away from usual. The windows are v1's **Choices**. For resting HR, Buchheit gives a smallest worthwhile change of about 2%; a single morning varies about 10%. Sleep uses the same display; no source on sleep baselines was opened, so it is a **Choice**. A day Garmin has no data for stays blank. v2 also sends the coach three more measured readings, each against the athlete's own usual range on the same method: overnight average heart rate, overnight breathing rate and daily steps (activity outside training). v1 stored these but never sent them. Sleep loss raises perceived effort (SMD 0.51) and lowers aerobic endurance (SMD −0.76) in a 2025 meta-analysis, so the coach uses them, with sleep hours, HRV and resting HR, to explain a ride where heart rate or RPE ran high for the power. Sleep stages are not sent: Garmin's stage scoring agreed with lab sleep studies only 50% of the time (κ 0.25, Miller 2022), the lowest of six devices tested. SpO2, floors and daily highest HR are kept but not sent; no check of wrist SpO2 accuracy was done (**Not checked**).

**What the coach gets and does:** the last 14 mornings against normal (v1 sent only the activity's own morning, against 60-day norms; annex Part B 16). It looks for a trend over several days before acting, and never acts on one morning. When heart rate ran high for the power, or RPE was high for the work, it checks the mornings before (short sleep, low HRV, high resting or overnight HR, fast breathing, a lot of walking) and names a likely link only when the readings show one, asking the athlete rather than asserting it.

## 10. FTP and max HR: tests and suggestions

**What they tell the coach:** when the numbers every other figure rests on need checking.

**Tests the coach can offer:**

| Test | Protocol | Result |
| --- | --- | --- |
| 20-minute (default) | Warm-up, then one 20-minute steady all-out effort | FTP = 95% of average power (Coggan and Allen) |
| 5-minute (v1) | One solid 5-minute effort, on another day from the 20-minute one | The 5-minute baseline; with the 20-minute test gives CP and W′ (section 7) |
| 8-minute | Two 8-minute all-out efforts, 10 min easy between | FTP = 90% of the higher (CTS) |
| Ramp | Steps rising each minute to exhaustion; a smart trainer helps but is not needed | FTP = 75% of best 1-minute power (TrainerRoad). Also gives a max HR |
| Critical power | 3, 7 and 12 minutes all-out, 30 min between | CP and W′ (section 7), not FTP |
| Progression | 5-10 min at 92-97% of a target FTP, then hold 100% as long as possible | Empirical Cycling's method; average of the whole test |

At onboarding, as v1 did, the app suggests a solid (not all-out) 5-minute and 20-minute effort on separate days, labelled as tests, and skips this for riders without power. Labelling a ride as a test sets the value from it (section 16). The 20-minute test is the default: one effort, no trainer needed, and the best studied (bias 1.4% ± 9.2% against lactate steady state, Borszcz 2019). The athlete keeps one FTP method, because each gives a slightly different number.

**When the coach suggests a new FTP or a test:**

1. IF above 1.05 for a ride or part of about 60 minutes: Coggan says this "is often a sign" FTP is set too low.
2. A ride's best 20 minutes at 95% is at least 3% above the current FTP (v1's rule). Only rides from the current FTP's start date count; no suggestion at or below an earlier open, accepted or dismissed one; an accepted raise applies from the day it is accepted. The coach asks whether it was all-out and steady; if the athlete confirms, 95% of it is a test result.
3. Maximal efforts (section 5) or CP from rides well above what the current FTP predicts: a reason to suggest a test, never a new FTP on their own.
4. After a long break or illness: suggest a test. Detraining costs about 4% of VO2 max within a month off and about 9% beyond (Zheng 2022). FTP is never lowered from ordinary rides, because an easy ride proves nothing about the limit.

**Max HR.** Measured, never from age: 220 − age can miss an individual by 7-12 bpm (Lach 2021). Hard training or racing often records a higher HR than a lab test (Semin 2008), so a ride whose highest 5-second average HR is above the current max is a reason to suggest raising it. As in v1, any sport counts and only chest-strap heart rate counts; wrist heart rate and 1-second spikes don't. The athlete confirms it was a real effort, not a sensor fault; no published spike rule for 1-second data was found, so the 5-second average is a **Choice**. Max HR is never lowered from rides.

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
| Sessions with Above threshold work | Plan about two sessions a week with Above threshold work at most, as a guide, not a limit: with three there is no published extra gain; studies are of well-trained and elite athletes, so call it a guide, and do not add a third just because the athlete asks. "Above threshold" is the app's own band (methods.md 137, SSR 316), not Stöggl's lactate definition | Stöggl and Sperlich 2015, Frontiers in Physiology 6:295, https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/ (read; review of well-trained and elite athletes; research): two a week proposed, one to three no extra benefit (Billat 1999, as quoted by that review, not opened) |
| Week shape | No published rule gives the shape of the week (which days, how far apart, the long ride, how many rides or hours); say so, build one week from the athlete's training days, their typical week of the last 6 weeks and their usual load, say it is built from their own weeks, and let them decide | Our design. Friel, The Cyclist's Training Bible 5th ed. 2018, ch 8 "Planning a Week", and Allen and Coggan, Training and Racing with a Power Meter 3rd ed., ch 5: CHAPTER TITLES ONLY, text unread, so nothing from them is stated |
| Strength days | Ask the athlete which days they lift (profile section "Other activities that matter", `cyclotron/athletes/_coach_profile.py` line 25) and how the legs feel, and plan around the answer; no published rule says where strength fits next to hard rides, so say so, keep it short, and let them change it | Llanos-Lagos, Ramirez-Campillo, Sáez de Villarreal 2025, Eur J Appl Physiol 126(1):193-222, https://pmc.ncbi.nlm.nih.gov/articles/PMC12881108/ (abstract, methods and protocol table read; discussion not seen; research) gives no placement rule. Placement: no published rule found |
| Events and pacing | With an event goal that has a date, plan back from that date and taper as below; with several events, ask which one matters most and plan for it (say this is your way of working). No published pacing targets fit the athlete's events: never give an event power target; say what the athlete has already held on similar efforts (best efforts show what was ridden, not a limit) and how far their W′ balance dropped on similar past efforts, labelled "from your own rides"; the athlete decides | Event goals with a date: `cyclotron/athletes/_profile_clean.py` lines 16 and 140 (type event, field by). Plan back from the date: existing M 122 (Friel's method per SSR 43; guide not read). Which event matters most: our design; Friel ch 5 "Getting Started" and ch 6 "Preparing to Race" are CHAPTER TITLES ONLY. Pacing: Abbiss and Laursen 2008, Sports Med 38(3):239-252, https://ro.ecu.edu.au/ecuworks/877 (ABSTRACT ONLY) says best pacing for events over 4 hours is poorly understood; Vieira-Cavalcante et al. 2023, Braz J Med Biol Res 55:e12351, https://pmc.ncbi.nlm.nih.gov/articles/PMC9828863 (read; 12 trained men, 4 km time trial) found no time difference between pacing strategies; Jones and Vanhatalo 2017, Sports Med 47 Suppl 1:65-78, https://pmc.ncbi.nlm.nih.gov/articles/PMC5371646 (first part read; research): CP and W′ can inform pacing, W′ recovery varies widely between people |
| No dated goal | Alternate base and build: after a stretch of build go back to base, and move to build when decoupling on long steady rides stays under 5%; no published rule gives block lengths, say so | Agreed by JP (16 Dec 2026, `docs/drafts/m3-coach-month.md` section 11 Q2); decoupling under 5% from Friel (section 6); block lengths: no published rule found |
| Testing timing | Suggest a test only when the signs say so (for example the app's own flags), never on a timer | Agreed by JP (16 Dec 2026, `docs/drafts/m3-coach-month.md` section 11 Q3) |
| Missed Above threshold session | Drop a missed session with Above threshold work rather than squeezing it in next to another; name a pattern of misses and ask what is behind it; say this is our way of working, not a published rule | Agreed by JP (16 Dec 2026, `docs/drafts/m3-coach-month.md` section 11 Q4); no published rule found |

**How the coach coaches:** autonomy-supportive. It gives the reason for each piece of advice, offers choices, and acknowledges the athlete's view (across 131 samples this went with stronger self-driven motivation, Mossman 2022).

## 12. What the coach is sent

The app does all the working out in Python when an activity arrives and stores the result as one compact bundle per activity (as v1's coach package did). The coach never reads raw records. Stored bundles are what past rides are compared from, so nothing is recomputed. Every Get coaching call sends the Coaching methods tab first, then the athlete's coach settings, then this package.

**Coach settings**, as v1 had them, set by each athlete: how much it asks and suggests (reviews only, questions, or suggestions), how much detail it gives (brief, standard or full), and how much encouragement (measured, moderate or plenty). Full notes go to rides, runs, hikes, and walks of 6 km or 90 minutes; other activities get a short note. Detail sets the most sections: brief 1, standard 2, full 3. Defaults: suggestions (JP, 10 Dec; v1's was reviews only), standard, measured. Every option's exact meaning is in annex C.16. Activities with several sessions (multisport) get no note, as v1. Everything is computed by the app; the coach never estimates a missing figure and says when one is missing.

1. The athlete: values in force (FTP, max HR, weight, CP, W′, each with date and method), goals and context from onboarding.
2. This activity: sport, indoor or outdoor and trainer mode, duration, moving time (runs, hikes and walks), work time, distance, ascent (outdoors), cadence, ride figures (section 2), power zones including time coasting at 0 W, HR zones, TRIMP, RPE, feel and notes or that they are missing. Runs carry pace and running dynamics, and strength sessions their work time, total sets and total reps.
3. Efforts, sets, climbs, best efforts, W′ used and the W′ balance low point (sections 5 and 7).
4. Aerobic efficiency and durability for this ride, and their trends (sections 6 and 8).
5. Fitness, fatigue and form for 6 weeks, and week-on-week load (section 4).
6. The last 14 mornings against normal (section 9).
7. Recent comparable activities: the 5 most recent of the same sport (rides also the same indoor or outdoor and the same kind from the data), with no length filter. Separately the last activity of the sport at least 90% as long. The last 3 earlier activities of any sport with the same Garmin workout name. History: the 3 longest activities of the sport, its 3 biggest weeks and the fitness peak (v1's **Choices**).
8. The athlete's data profile (section 13), with power records trimmed to 8 durations as v1 did (5 s, 1, 5, 20 and 60 min, 2, 4 and 6 h), and the workout execution score (section 14) when the ride followed a workout.
9. Any FTP, CP or max HR signal or coach flag that fired (sections 10 and 15).
10. The last 5 notes of the same sport (date, headline, section titles), open flags, this activity's questions and answers and the last 5 activities' threads (each message at most 2,000 characters).
11. The current plan and this week's sessions (from 2.2).

The note then covers: how the activity went, how it compares with the comparable ones, what it does to the plan, what is improving or slipping (efficiency, durability, best efforts, CP), and what to do next.

## 13. Athlete data profile

**What it tells the coach:** who this athlete is as a rider right now, without re-reading every ride.

**How the app works it out:** worked out in Python after every sync and stored, as v1 did. It has nine parts:

1. **Records:** best power at every duration in section 5's list (21 durations). Each one is dated, for all time, 90 days and 6 weeks, and never extrapolated.
2. **Coverage:** durations with no real effort on record, so the coach says so instead of guessing. Up to 60 minutes, a record counts as real when at least half of it falls inside an effort the app found, or the ride was a test of that length.
3. **Typical rides** per kind from the data, indoor and outdoor apart, over the last 6 weeks: duration, NP, IF, average HR, cadence and rides per week.
4. **Aerobic trend** (sections 6 and 8): medians with ride counts, indoor and outdoor together. EF is the last 6 weeks against the 6 before; drift is the last 6 weeks; durability is the latest 10 kJ/kg reading; plus watts at set HR.
5. **Capacity:** FTP, CP and W′ with their dates and methods.
6. **Load:** weekly hours and TRIMP by activity type; fitness, fatigue and form.
7. **Recovery norms:** the usual range (20th to 80th percentile) and median of resting HR, HRV and sleep hours over the last 60 days (v1's rule; the markers in section 9 use their own 28-day window).
8. **Technique** on rides with Garmin Rally pedals: cadence, left/right balance, platform centre offset and time standing. Compared once there are 5 rides.
9. **Cycling VO2 max:** VO2 max (ml/kg/min) = 16.6 + 8.87 × best 5-minute power in W/kg (Sitko 2021, 46 road cyclists, R² about 0.61-0.77), from the best 5 minutes in the last 42 days, each ride's W/kg using that ride's own weight, as v1 did; none when the window has no ride. It is an estimate from a field effort, and the coach says so.

Records, the aerobic trend and recovery norms are worked out as they stood on the activity's day, so a later ride never leaks into an earlier note (v1's `as_of`); the other parts are current. Exact rules for each part: annex C.12.

**What the coach gets and does:** the whole profile with every call, with power records trimmed to the 8 durations in section 12 as v1 did to keep the package small. v1 sent only those records and the 6-week EF and drift; sending the rest (coverage, typical rides, trends) is a v2 change, annex Part B 19. It uses records and coverage to judge a best effort, typical rides to say whether this ride was normal for its type, and the trends to name what is improving or slipping.

## 14. Workout execution

**What it tells the coach:** how well a structured workout was ridden.

**How the app works it out**, as v1 did, from the FIT file's workout steps:

- Only active and interval steps count; warm-up, cool-down, rest and recovery are left out.
- Each step's score is the share of its seconds, after a spin-up allowance, with 3-second power (or HR) inside the step's target. The workout's score is the steps' scores weighted by time.
- Targets are read the way Garmin's workout format writes them: % of FTP, watts, % of max HR, bpm or a zone, using the app's zones for that day.
- Every power target type is scored on 3-second power, HR targets on 1-second HR. Seconds with no sensor value still count against the step. Spin-up is the athlete's setting, 0-60 s, default 0.
- Bands as Garmin's execution score: Good 67-100%, Average 34-66%, Low 0-33%, on the rounded %.
- ERG rides get no score, because the trainer holds the power. Instead they get completion: time ridden on workout steps against the planned time of all steps, not capped at 100%; none if any step is untimed or a repeat.

**What the coach gets and does:** the score per step and for the workout, and completion for ERG rides. It names steps that were missed, links them to fatigue, pacing or a target that was too hard, and uses them when proposing the next session.

## 15. Coach flags

**What it tells the coach:** something in the stored figures needs the athlete's attention, even with no new ride.

**How the app works it out:** Python decides when a flag is due, from stored figures only, as v1 did. The coach only words it: what was found and one thing to consider. The rules, in priority order, are all v1's **Choices** unless a source is named:

1. **Recovery:** the recovery marker on today (section 9: 3 days running), plus a second sign: 7-day load at 1.5 times usual or more, RPE 2 or more above usual for that ride type in the last 3 days, or Weak or Very weak feel in the last 3 days.
2. **FTP retest:** 2 of 3 signs over the last 3 weeks against the 6 before: watts at a set HR 3% or more down; RPE up 1 or more for the same ride type and intensity; power steps from 90% of FTP (the Z4 floor; v1's text said 91%, its code uses 90%) under 70% in range on 2 workouts.
3. **FTP raise and 4. max HR raise:** the signals in section 10.
5. **Load level:** 7-day load at 90% or more of the athlete's own peak before past breaks they marked. Needs 2 marked breaks.
6. **Intensity mix:** the last 4 weeks don't fit the mix the athlete chose (pyramidal, polarised or threshold). Needs 4 weeks and 8 activities.
7. **Fitness:** the fitness line (section 16) turns green (up, once per green spell), or is red on every one of 21 days (down).
8. **Sleep:** 7-day average below the athlete's usual range on 3 days running.
9. **Weight:** outside the usual range on the same side 3 days running and at least 1% away.

Input level, as v1: recovery, fitness, sleep and weight show at every level; FTP retest, the raises, load level and intensity mix only at questions or suggestions.

Limits, also v1's: at most one new flag a week (recovery and suggestions exempt), no repeat while open, none for 6 weeks after "not relevant", and after "noted" only once the figure has moved a full threshold further. Each rule's exact repeat threshold: annex C.13.

**What the coach gets and does:** nothing until the athlete asks (JP, 10 Dec). Home shows each flag as the app's own plain text with the figures behind it, at no token cost. Tapping it opens Coach chat; "Ask the coach" sends the flag package, and the coach explains it and proposes an action card (D4). New records (any of the 21 power durations, best block EF, best durability) are notices too.

## 16. Training trends and checks

**What they tell the coach:** where the athlete is going over weeks, and whether a ride was what its label says.

**How the app works them out**, worked out daily and stored, as v1 did. All thresholds are v1's **Choices**, agreed with JP in v1 unless a source is named:

- **Watts at a set heart rate:** the set HR is the middle of HR Z2 from max HR (the athlete can override it). Watts = the median power of endurance-ride minutes within 4 bpm of it over the last 4 weeks, from HR minutes (section 8). It needs 5 such minutes; with fewer, a straight-line fit through 10 or more minutes, as v1.
- **Fitness line:** the % change of EF and of watts at set HR from the athlete's baseline, averaged. Current EF is the median of the last 6 endurance rides. The baseline is the 6 weeks starting with the first endurance ride after the athlete's last training break (or their first endurance ride ever); it counts only once the 6 weeks are complete and needs 5 rides. The watts part restarts when set HR changes; if one part is missing the line uses the other. It shows green or red only when the line has moved more than 3% from a week before and the last two endurance rides agree; otherwise grey.
- **Load against usual:** 7-day TRIMP against the average week of the 6 weeks before; blank until 49 days of history.
- **Intensity mix:** time in three bands (Power Z1-2, Z3-4, Z5 and up; or HR zones without power: Below Z1 + Z1-2 under 82% max HR as Low aerobic, Z3-4 82-92% as High aerobic, Z5 + Above max at 92% and up as Above threshold, aligned with the Power split and Stöggl and Sperlich 2015's >90% max HR definition of high intensity) over 7 days, 4 and 6 weeks. These are checked against the mix the athlete chose: pyramidal (low 65-85%, middle 12-28%, high 3-10%), polarised (72-85, 0-10, 10-20) or threshold (40-60, 35-55, 0-12). A week counts as shifted when a band moved 1.5 points from its 4-week share.
- **Training breaks:** 14 days or more with no activity, or a run of days with 7-day load under half the usual. The coach asks the athlete what the break was: easy week, training break or other. Breaks that overlap or touch join.
- **Heart-rate check** (needs an FTP for the day; changed by JP, 11 Dec): a ride whose data shows it was easy or steady, with 20 minutes or more of both HR and power, is flagged when the share of time HR spent in Z3 and up is 35 points or more over power's (v1's numbers): heart rate ran high for the power. The app asks "anything going on?" (poor sleep, getting ill, heat, stress); the answer, blank allowed, goes to the coach as a note, so it can tell illness from lost fitness. An open check holds back coaching on that ride until answered. There is no off day: every ride counts in every trend, because a run of bad days is itself a trend.
- **Test results** (2.1, with suggestions; JP 11 Dec kept this in 2.1): choosing "20-minute test" sets FTP to 95% of its best 20 minutes from that day (after the athlete confirms), even if lower; a "5-minute test" sets the 5-minute baseline. A test label is refused on a ride without 20 (or 5) minutes of power. Removing it deletes the test and brings back any typed FTP for that day. The manual lap within ±10% of the test length with the highest power is shown alongside.

**What the coach gets and does:** all of these in the data profile and the flags. It uses the fitness line and intensity mix to judge whether the plan is working, and asks about breaks and the heart-rate check instead of guessing.

## 17. How ride data is prepared

Pauses come only from the device's timer events. Between records the last value carries on, because smart recording writes only on change. A missing field is no data, never zero. A window average counts only when at least half its seconds have data. Stops: a pause, or under 1 km/h, of 3 minutes or more; stops under 60 s apart join. These are v1's rules, agreed with JP, and every figure above is worked out from that series. The full list (carry-forward across pauses, files cut short, multisport, indoor and trainer detection, settings frozen on first processing) is annex C.1.

## 18. Coaching knowledge carried from v1's methods reference

v1 kept these in `docs/ref/coaching-methods.md`, which was never sent to its coach. Each was re-checked against its source on 10 Dec 2026, and v2 sends them to the coach (Coaching methods tab).

| What the coach knows | How it uses it | Source |
| --- | --- | --- |
| Power profile: best 5 s, 1 min, 5 min and FTP in W/kg. Shapes: flat (all-rounder, usual for non-elite riders); falling from 5 s to FTP (sprinter); rising (time trialist); inverted V (pursuiter, or threshold not yet developed); a sharp V usually means bad data. Proxies only, and meant for comparing a rider with themselves | Describes the rider's strengths and limiters from the records (section 13), only from true best efforts | Coggan, power profiling (TrainingPeaks) |
| FTP rating by W/kg (Allen and Coggan 2010, as Garmin prints it). Men: Superior 5.05 and up, Excellent 3.93-5.04, Good 2.79-3.92, Fair 2.23-2.78, Untrained under 2.23. Women: Superior 4.30 and up, Excellent 3.33-4.29, Good 2.36-3.32, Fair 1.90-2.35, Untrained under 1.90 | Shown beside FTP; the coach names the band only when the athlete asks how they compare. v1 had the men's Untrained line wrong (under 1.90) | Garmin Edge manual, FTP ratings |
| Riders with a large W′ get a 20-minute figure raised by it; the size of the effect isn't settled | Treats a 20-minute test from a punchy rider with care and offers the CP test | Practitioners' note, as v1; marked unsettled |
| RPE rises against power and HR as fatigue builds (Grand Tour riders, effect sizes 0.79-1.79) | Reads RPE rising for the same work as a fatigue sign alongside the morning readings | Sanders 2018 |
| Submaximal HR rising is not a clear sign of fatigue; a fall of about 1% or more can mark a real gain | Never reads one ride's higher HR as fatigue | Buchheit 2014 |
| Functionally overreached endurance athletes often adapt less | Raises recovery when load is well above usual and recovery markers are on; this line now sits inside the "Staying tired" bullet | Bellinger 2020 (evidence mixed) |
| Heart rate drift grows in heat and with dehydration | Allows for heat and fluid before reading drift as fitness | Montain and Coyle 1992 |
| Carbohydrate during long rides protected power at the first ventilatory threshold after about 150 minutes (−3% against −6%); 5-minute time-trial power did not differ. No agreed protocol | Asks about fuelling when late-ride durability is poor. v1 had this wrong: it said 5-minute power was protected | AUT 2024 (n = 12) |
| Endurance holds up to 15 weeks on 2 sessions a week, or with volume cut by a third to two thirds, if intensity is kept | Plans busy spells and breaks: keep some hard work, cut volume | Spiering 2021 |
| In running, HR at fixed speeds tracks fitness (r 0.51-0.88), better at harder intensities | Uses run HR at similar pace the way it uses watts at set HR | Running HR review 2023 |
| Two sessions a week with Above threshold work as a guide: about two high-intensity sessions a week "have been proposed" without chronic stress; one to three gave no extra benefit (published proposal for well-trained and elite athletes) | In "Looking ahead" (after-ride note), do not suggest another session with Above threshold work when the week already holds two | Stöggl and Sperlich 2015, Frontiers in Physiology 6:295, https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/ (read; review of well-trained and elite athletes; research); Billat 1999, as quoted by that review, not opened |
| Heavy strength work beside riding: heavy strength training (80% of one-rep max or more) improved cycling performance (effect 0.463) mainly through efficiency/cycling economy and short-burst power, with low certainty; those studies tested heavy lifting, not bodyweight work | Never promise a gain; never prescribe sets, reps or loads; if asked about bodyweight work, say studies tested heavy lifting and neither praise nor dismiss it; with input level suggestions, may suggest starting or keeping strength work once, under "Looking ahead", never as a card (no-loads rule and once-only suggestion are our design, not published) | Llanos-Lagos, Ramirez-Campillo, Sáez de Villarreal 2025, Eur J Appl Physiol 126(1):193-222, https://pmc.ncbi.nlm.nih.gov/articles/PMC12881108/ (abstract, methods and protocol table read; discussion not seen; research). Berryman et al. 2018, IJSPP 13(1):57-63, https://pubmed.ncbi.nlm.nih.gov/28459360/ (ABSTRACT ONLY; research): not used for any number in the wording. Rønnestad and Mujika 2013 (SUMMARY ONLY): not used. No-loads rule and once-only suggestion: our design, not published |
| Event rehearsal: no published pacing targets for recreational riders were found (best pacing for events over 4 hours is poorly understood; 4 km TT study found no time difference between pacing strategies) | When the athlete says a ride was a rehearsal for an event, say what it showed from their own efforts; never give a race target from it | Our design (JP approved 16 Dec). Abbiss and Laursen 2008, Sports Med 38(3):239-252, https://ro.ecu.edu.au/ecuworks/877 (ABSTRACT ONLY); Vieira-Cavalcante et al. 2023, Braz J Med Biol Res 55:e12351, https://pmc.ncbi.nlm.nih.gov/articles/PMC9828863 (read; 12 trained men, 4 km time trial) |
| Staying tired (five-step fatigue response and sleep): no single sleep target fits everyone (individual need; refer moderate to severe sleep problems to a sleep professional; advising more sleep can make insomnia worse); other causes must be excluded and no overtraining marker is generally accepted; no published rule says how long to rest | One odd morning is nothing; marker on (3 days running, SSR 185) plus a second sign proposes a lighter day or two and asks what changed; if markers stay on or tiredness does not lift, go by return to own usual range (the app's rule, not published) and offer an easier week or break action (`house.md` 39-41); ongoing tiredness, performance drop, illness symptoms or ongoing poor sleep -> say a professional is the one to ask once, never diagnose overtraining or list medical causes, never tell an athlete with ongoing sleep trouble just to sleep more; read sleep against own usual | Meeusen et al. 2013, Eur J Sport Sci 13(1):1-24, https://dspace.lboro.ac.uk/2134/17104 (ABSTRACT ONLY; consensus; research; used only for "never diagnose, send to a professional"). Walsh et al. 2021, Br J Sports Med 55(7):356-368, https://researchonline.ljmu.ac.uk/id/eprint/16297/ (read through the conclusion; narrative review plus expert consensus). Bellinger 2020 (see row above). Rest-until-own-range step: the app's rule, not published |

## Decided by JP (10 Dec 2026)

1. **Body Battery and Sleep Score** are left out: they are Garmin's own estimates. Sleep hours stay.
2. **Estimated FTP** (95% of the best 20 minutes in 6 weeks) is shown on Home, labelled "from rides", next to the real FTP, not instead of it. When it is well above the real FTP, the coach suggests a test (section 10).
3. **Figures v1 only showed on screen** (gear ratios, battery marks, Rally power phase, running-dynamics colour bands, strength volume and the like; annex C.18) are left out. They are in Garmin Connect, v2 is not a copy of it, and they are of no use to a coach.

## Open points

None blocks D3. None is filled with an invented number.

1. Power zone 7: settled. Garmin's 150% is used, as v1 did (section 3).
2. Start value of fitness and fatigue for a new athlete: none published. The history fetched at onboarding lets them settle; Home says when they are still settling.
3. Load for activities without heart rate: session RPE is shown beside load, not added, until a source says how to combine them.
4. Women's TRIMP constant: peer-reviewed A = 0.86 is used; one 2025 preprint gives 0.64.
5. Durability kJ/kg steps and the 90-day windows are Choices; D3 checks them on JP's and Sofia's real rides.
6. Own climb smoothing: checked against ClimbPro in D3.

## v1 coverage check

Every file in v1 (JRyds/cyclotron at v1.1.1, commit 1237691) checked against this methodology on 10 Dec 2026, then re-checked line by line after Gemini's two checks the same day. "Annex" means `v1-rules-carried.md`, which holds v1's exact rules (Part C), every named constant (Part D) and the edge cases from Gemini's second check (Part E). "Screens or plumbing" means the file only draws pages, stores or fetches data, or runs the server, with no figure or coaching rule; those belong to D3.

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

## Sources

**NP, IF, TSS, VI, pauses:** [Coggan, NP, IF and TSS](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/); [TrainingPeaks Help, TSS](https://help.trainingpeaks.com/hc/en-us/articles/204071944); [VI](https://help.trainingpeaks.com/hc/en-us/articles/204071734-Variability-Index-VI); [Garmin Connect vs TrainingPeaks](https://help.trainingpeaks.com/hc/en-us/articles/204070234-Why-is-there-a-difference-in-my-data-between-Garmin-Connect-and-TrainingPeaks); [intervals.icu, normalised watts](https://forum.intervals.icu/t/normalised-watts-weighted-average-power/7464).

**Zones:** [Coggan, power levels](https://www.trainingpeaks.com/learn/articles/power-training-levels/); [Seiler 2010, IJSPP, training intensity distribution](https://pubmed.ncbi.nlm.nih.gov/20861519/) (Table 1; 5-zone intensity scale adapted from Olympiatoppen, Norwegian Olympic Federation, 55/72/82/87/92% max HR); [Meixner 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/); [Stöggl and Sperlich 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/).

**Load:** [Cejuela Anta and Esteve-Lanao 2011, TRIMP](https://www.redalyc.org/pdf/3010/301023466003.pdf); [Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188); [TrainingPeaks, Fitness CTL](https://help.trainingpeaks.com/hc/en-us/articles/204071884-Fitness-CTL); [Performance Management Chart](https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/); [TSS vs hrTSS](https://www.trainingpeaks.com/learn/articles/training-with-tss-vs-hrtss-whats-the-difference/); [Haddad 2017, session RPE](https://pmc.ncbi.nlm.nih.gov/articles/PMC5673663/); [Impellizzeri 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938).

**Efforts and climbs:** [Liversedge, GoldenCheetah interval detection and W′bal](https://markliversedge.blogspot.com/); [Allen, What is a match (TrainingPeaks)](https://www.trainingpeaks.com/blog/what-is-a-match/); [TrainerRoad, sweet spot](https://www.trainerroad.com/sweet-spot-training); [Coggan, power profiling](https://www.trainingpeaks.com/learn/articles/power-profiling/); [Pallarés 2022](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4); [Garmin Edge 840, ClimbPro](https://www8.garmin.com/manuals/webhelp/GUID-16B12CFE-F96E-4DE9-9F5F-8C4A5936D3B9/EN-US/GUID-EBAEC138-B55A-4730-8C10-DF21A40302A9.html); [Edge 1040, climb categories](https://www8.garmin.com/manuals/webhelp/GUID-0083D0A0-EA6E-41F0-8207-3F1498875E61/EN-GB/GUID-913F9C1F-7348-4BEB-8382-6699DB1E3DE3.html); [Strava, climb categories](https://support.strava.com/en-us/articles/15402015-how-does-strava-categorize-climbs).

**Aerobic efficiency:** [TrainingPeaks Help, Efficiency Factor and decoupling](https://help.trainingpeaks.com/hc/en-us/articles/204071724-Aerobic-Decoupling-and-Efficiency-Factor); [Friel, aerobic decoupling (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/aerobic-endurance-and-decoupling/); [Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188).

**CP, W′ and durability:** [Karsten 2015, CP field testing](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/); [Karsten 2021, CP vs FTP](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862708); Skiba et al. 2012, Med Sci Sports Exerc 44(8), W′ balance; [Hunter, Maunder et al. 2025, Exp Physiol, durability](https://openrepository.aut.ac.nz/items/e4ed557d-8c56-44ba-9eac-520fc0ae1aae); Spragg et al. 2024, prior work intensity and the power-duration curve.

**FTP and max HR:** [Carmichael, FTP tests](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/); [TrainerRoad, ramp test](https://support.trainerroad.com/hc/en-us/articles/360003910912-How-to-Test-With-the-Ramp-Test); [Moore, FTP protocols](https://www.trainingpeaks.com/blog/the-physiology-of-ftp-and-new-testing-protocols/); [Borszcz 2019](https://pubmed.ncbi.nlm.nih.gov/30676826/); [Zheng 2022, detraining](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/); [Lach 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801); [Semin 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761916).

**Planning and coaching style:** [Rowe, annual plan guide](https://www.trainingpeaks.com/learn/articles/the-comprehensive-guide-to-creating-an-annual-training-plan/); [Friel, ramp rate](https://www.trainingpeaks.com/learn/articles/why-ramp-rate-is-an-important-training-metric/); [Oliveira 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428); [Rosenblat 2025](https://www.stir.ac.uk/research/hub/publication/2095779); [Almquist 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8921659); [Bosquet 2007](https://pubmed.ncbi.nlm.nih.gov/17762369/); [Wang 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10171681/); [Mossman 2022](https://selfdeterminationtheory.org/wp-content/uploads/2022/02/InPress_MossmanSlempEtAl_Autonomy.pdf).

**Coaching knowledge from v1's reference:** [Garmin Edge manual, FTP ratings](https://www8.garmin.com/manuals/webhelp/GUID-16B12CFE-F96E-4DE9-9F5F-8C4A5936D3B9/EN-US/GUID-1F58FA8E-09FF-4E51-B9B4-C4B83ED1D6CE.html); [Sanders 2018](https://stir.ac.uk/research/hub/publication/876195); [Bellinger 2020](https://pubmed.ncbi.nlm.nih.gov/32064575/); [Montain and Coyle 1992](https://pubmed.ncbi.nlm.nih.gov/1447078/); [AUT 2024, carbohydrate and durability](https://openrepository.aut.ac.nz/items/795f1386-a8e9-46bb-b661-5928ee7c1ed8); [Spiering 2021](https://pubmed.ncbi.nlm.nih.gov/33629972); [Running HR review 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9940993); [Sleep deprivation and performance, meta-analysis 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11996801/); [Miller 2022, six wearables against polysomnography](https://pubmed.ncbi.nlm.nih.gov/36016077/); Garmin Connect's power zones as recorded in v1's `docs/ref/connect-performance.md`.
