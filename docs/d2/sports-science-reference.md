# CycloTron Coach sports science reference (D2)

Dec 10, 2026 · @JP

This is the reference the app's figures, FTP and max HR suggestions, climb detection and plans are built from. Every formula and threshold below comes from a published source listed at the end; anything not found is marked unknown. The text the coach is actually sent is the second tab.

## How to read this

Each method carries one of four grades, so the code and the coach know how much weight it bears.

| Grade | Meaning | Example |
| --- | --- | --- |
| Research | Peer-reviewed study or review | Taper of about 2 weeks with volume cut 41-60% |
| Method owner | The published definition by whoever owns the method | TSS formula (TrainingPeaks), ClimbPro rule (Garmin) |
| Coaching practice | A named coach's experience, no study behind it | CTL ramp of 5-8 points a week (Friel) |
| Unknown | Searched for and not found | A published rule for joining climbs split by a dip |

The app may use Research and Method owner figures as fixed rules. Coaching practice goes to the coach as guidance it can weigh, never as a hard threshold. An Unknown is listed under Open points and is not filled with a made-up number.

In code this reference becomes one module, the sports-science module, as the brief sets out: pure formulas with no database or screen code, used by other modules only through its one small interface file. D3 defines that interface; this doc defines what is inside it.

Scope follows the product brief: the app's own figures from recorded power and heart rate (2.0), FTP and max HR suggestions (2.1), and planning (2.2). Garmin's estimates (FTP, max HR, VO2 max, Training Status, Training Effect, Body Battery, Sleep Score, stress) are not used anywhere. Version 1's `docs/ref/coaching-methods.md` was used as a list of leads; every claim below was re-opened on 10 Dec 2026.

## Ride figures from power

The app computes Normalized Power itself from the recorded power series, then Intensity Factor and TSS from it and the FTP in force that day. NP, IF and TSS are Andrew Coggan's methods, trademarked by TrainingPeaks ([Coggan, TrainingPeaks](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/)).

**Normalized Power (NP).** Method owner. Four steps: a 30-second rolling average of power; each value raised to the fourth power; the mean of those; the fourth root of the mean ([Epton, TrainingPeaks coach blog](https://www.trainingpeaks.com/coach-blog/normalized-power-how-coaches-use/); same steps in [TrainerRoad](https://www.trainerroad.com/blog/normalized-power-what-it-is-and-how-to-use-it/), which dates NP to Coggan's *Training and Racing with a Power Meter*, 2006). NP is only given for a ride or a part of a ride longer than 30 seconds ([Coggan](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/)).

```latex
NP = \left( \frac{1}{n} \sum_{i=1}^{n} \bar{P}_{30,i}^{\,4} \right)^{1/4}
```

**Intensity Factor (IF).** Method owner. NP divided by FTP ([Coggan](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/)).

**Training Stress Score (TSS).** Method owner. One hour at FTP scores 100 by definition ([TrainingPeaks Help](https://help.trainingpeaks.com/hc/en-us/articles/204071944)). TSS = (seconds × NP × IF) / (FTP × 3600) × 100 ([TrainingPeaks, TSS vs hrTSS](https://www.trainingpeaks.com/learn/articles/training-with-tss-vs-hrtss-whats-the-difference/)), which simplifies to hours × IF² × 100.

```latex
TSS = \frac{t_{s} \times NP \times IF}{FTP \times 3600} \times 100 = \text{hours} \times IF^{2} \times 100
```

Coggan's guide to a single ride's TSS, Method owner ([Coggan](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/)):

| TSS | Coggan's description |
| --- | --- |
| Under 150 | Low: recovery generally complete by the next day |
| 150-300 | Medium: some fatigue may remain the next day, gone by the second |
| 300-450 | High: some fatigue may remain even after two days |
| Over 450 | Very high: fatigue lasting several days likely |

**Variability Index (VI).** Coaching practice. NP divided by average power. Version 1 sourced it to a coach's slides only; no method-owner page was opened for it, so it is shown to the coach as context, never used as a threshold.

**Work.** Recorded power summed over the ride, in kJ. Plain physics: 1 W for 1 s is 1 J.

**Which seconds count.** The sources differ. TrainingPeaks uses the whole series; intervals.icu leaves out time not moving ([intervals.icu forum, t/1661](https://forum.intervals.icu/t/how-is-calculated-training-load/1661), the author: "no TSS earned while in the coffee shop"); version 1 used timer time (the FIT file's timer, which stops on auto-pause). None of the opened pages says how pauses enter the 30-second rolling average. Recommendation for D3: timer time for TSS and for NP's rolling window, with zeros while pedalling stopped but the timer running kept as real zero power, so a hand check against Garmin Connect is possible. Marked as a choice, listed in Open points.

**TSS depends on FTP.** Every IF and TSS scales with the FTP used, so a wrong FTP makes every load figure wrong. That is why FTP suggestions (below) matter.

## Heart-rate load: TRIMP

TRIMP is the load figure for every activity with heart rate, rides included, so runs, hikes and gym sessions count in the same load as rides. Rides with power also get TSS.

**Banister's TRIMP.** Research. Minutes × ΔHR × A × e^(B × ΔHR), where ΔHR = (exercise HR − resting HR) / (max HR − resting HR); men A = 0.64, B = 1.92; women A = 0.86, B = 1.67 ([Cejuela Anta and Esteve-Lanao 2011, J Hum Sport Exerc](https://www.redalyc.org/pdf/3010/301023466003.pdf), citing Banister and Calvert 1980). The B values agree in [Matomäki et al. 2024, IJSPP](https://jyx.jyu.fi/bitstreams/6f0110b0-7abc-4be0-803d-eb42caa91ca6/download), citing Morton, Fitz-Clarke and Banister 1990.

```latex
TRIMP = \sum_{\text{seconds}} \frac{1}{60} \times \Delta HR \times A \times e^{B \times \Delta HR}, \qquad \Delta HR = \frac{HR - HR_{rest}}{HR_{max} - HR_{rest}}
```

The published form uses one average HR for the session. Version 1 summed it second by second, which is the same formula applied to each second; that suits interval rides, where one average hides the hard parts. Recommendation: keep the per-second sum, clamp ΔHR between 0 and 1 (as v1 did), and use timer time.

One conflict to note: [Phillips et al. 2025 (arXiv, Google)](https://arxiv.org/html/2508.11613v2) writes A = 0.64 for both sexes with only B differing. The two peer-reviewed papers above give A = 0.86 for women. This reference follows the peer-reviewed form.

**The sex weighting needs the athlete's sex.** The app must hold sex for this reason only, as v1 did. The onboarding form in the brief does not list it yet; D3 adds it.

**Resting HR: a rolling baseline, not one morning.** A single morning reading is noisy. [Buchheit 2014, Front Physiol](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188) puts resting HR's day-to-day typical error at about 10% and finds changes only show in the average of at least 3-4 days. Weekly rolling averages beat single days for morning HRV in [Plews 2014 (PhD thesis, AUT)](https://openrepository.aut.ac.nz/items/d7b41d29-e92e-4acf-90ea-ed68d84d6c73), which also asks for at least 3 valid readings a week. No source sets a window for the resting HR inside TRIMP.

Recommendation, graded Research for the averaging and a choice for the window: resting HR for TRIMP = the mean of Garmin's measured resting HR over the 7 days ending on the activity's day, needing at least 3 readings; if fewer, TRIMP waits, as v1 did, and is never estimated. This follows the brief's rule that a missing day stays blank.

**Other heart-rate methods considered.** Individualised TRIMP (weighting from the athlete's own lactate curve) had the strongest link to fitness changes in 15 trained cyclists, with TSS close behind (r 0.81 and 0.75 against power at 2 mmol/L) ([Sanders et al. 2017, IJSPP](https://hull-repository.worktribe.com/output/443086/methods-of-monitoring-training-load-and-their-relationships-to-changes-in-fitness-and-performance-in-competitive-road-cyclists)). It needs a lab test, so it is out of scope. hrTSS needs threshold HR, which the app does not collect ([TrainingPeaks Help](https://help.trainingpeaks.com/hc/en-us/articles/204071944)).

**Activities without heart rate.** Session RPE: the athlete's 0-10 rating × minutes, valid and reliable across 36 studies ([Haddad et al. 2017, Front Neurosci](https://pmc.ncbi.nlm.nih.gov/articles/PMC5673663/)). The brief already takes RPE from the FIT file when recorded. Session RPE units are not TRIMP units, so it is shown beside load, not added to it. Listed in Open points.

**TSS and TRIMP are not added together.** They are on different scales. Fitness, fatigue and form run on one of them (next section).

## Fitness, fatigue and form

Fitness and fatigue are exponentially weighted averages of daily load with time constants of 42 and 7 days; form is fitness minus fatigue. This is TrainingPeaks' Performance Management Chart, built on Banister's impulse-response model.

**The model.** Research. Banister et al. (1975) model performance as a starting level plus a fitness term minus a fatigue term, each a decaying sum of past daily loads with its own gain and time constant ([Ceddia, Bondell and Taylor 2025, arXiv](https://arxiv.org/html/2505.20859v1)).

**The app's version.** Method owner. TrainingPeaks: fitness (CTL) is "an exponentially weighted average of the last 42 days", fatigue (ATL) the same over 7 days, and form (TSB) is yesterday's fitness minus yesterday's fatigue ([Stephenson, TrainingPeaks](https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/)). Its formula ([TrainingPeaks Help, Fitness CTL](https://help.trainingpeaks.com/hc/en-us/articles/204071884-Fitness-CTL)):

```latex
CTL_{today} = CTL_{yesterday} + \left( Load_{today} - CTL_{yesterday} \right) \times \frac{1}{42}
```

ATL is the same with 7. GoldenCheetah uses the exact exponential weight e^(−1/T) instead of 1/T, which its developer calls the exact form of which 1/T is the first-order approximation ([GoldenCheetah users list](https://groups.google.com/g/golden-cheetah-users/c/tlfIMDcJab4)). intervals.icu uses 42 and 7 by default and shows form from the same day's values, not yesterday's ([intervals.icu fitness guide](https://forum.intervals.icu/t/fitness-page-a-guide-to-getting-started/17702)).

Recommendation: TrainingPeaks' 1/T form with 42 and 7, so the numbers can be compared with any TrainingPeaks reference; form from yesterday's values. The start value for a new athlete is not given by any source opened; v1's 90-day history fetch would let it settle (listed in Open points).

**Which load feeds it.** TSS and TRIMP are different scales and must not be mixed in one curve. Recommendation: fitness, fatigue and form run on TRIMP, because every activity with heart rate has it, for both athletes, whether or not a power meter was used. TSS stays a per-ride figure. This is a choice, not a published rule. intervals.icu takes the other road: its heart-rate load (HRSS, from the Elevate project) is "TRIMP normalized to more closely match power based training load", by a formula not published on the page opened ([intervals.icu forum, t/10200](https://forum.intervals.icu/t/bannisters-trimp/10200)).

**What form means.** Method owner. TrainingPeaks' general guide is form between slightly negative and +25, and says this is not one target for everyone; very high form may mean fitness was lost in a long taper ([Stephenson, TrainingPeaks](https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/)). intervals.icu marks −30 as the edge of its red band ([intervals.icu guide](https://forum.intervals.icu/t/fitness-page-a-guide-to-getting-started/17702)). Both bands were set for TSS-scale load; on TRIMP they are not transferable, so the coach gets the trend and the athlete's own history, never these numbers as alarms.

**Limits.** Research. The model's fitted time constants vary widely between people: in rugby players they ranged 20 ± 14 and 11 ± 7 days ([Williams et al. 2018, J Sports Sci Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC6090397)). Optimising the plain model recommends training maximally or not at all, so it cannot plan a taper by itself ([Ceddia et al. 2025](https://arxiv.org/html/2505.20859v1)). The acute:chronic workload ratio built from the same idea is unsupported and should not set injury thresholds ([Impellizzeri et al. 2020, J Athl Train](https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938)). So the app shows fitness, fatigue and form as trends for the coach to reason about, and no alert fires on them.

## Zones

Power zones are Coggan's seven levels as % of FTP; heart-rate zones are Garmin's five zones as % of max HR, so both can be typed into Garmin unchanged.

**Power: Coggan's levels.** Method owner ([Coggan, Cycling Power Zones Explained](https://www.trainingpeaks.com/learn/articles/power-training-levels/)).

| Zone | Name | % of FTP |
| --- | --- | --- |
| 1 | Active Recovery | under 55 |
| 2 | Endurance | 56-75 |
| 3 | Tempo | 76-90 |
| 4 | Lactate Threshold | 91-105 |
| 5 | VO2 Max | 106-120 |
| 6 | Anaerobic Capacity | over 121 |
| 7 | Neuromuscular Power | no % given |

Coggan publishes whole-number gaps (55 then 56) and gives Level 7 no power range: it is judged only against prior similar efforts. Garmin lets zones be entered as % of FTP ([Edge 1040 manual, Setting Your Power Zones](https://www8.garmin.com/manuals-apac/webhelp/edge1040/EN-SG/GUID-EFF3643D-5E05-4D5B-91DF-C01C1F20875E-1586.html)), but Garmin's own default percentages were not found in its manual. Version 1 used zone starts at 55, 75, 90, 105, 120 and 150% of FTP, read from JP's Garmin account; v1 itself recorded that it could not tell whether those were Garmin's defaults or set by hand. Recommendation: zone 1-6 edges at 55, 75, 90, 105 and 120% (Coggan's tops, gaps closed upward), and the zone 6/7 edge left as an Open point, since 150% has no published source.

**Heart rate: Garmin's % of max HR.** Method owner ([Garmin Edge 1030 manual, Heart Rate Zone Calculations](https://www8.garmin.com/manuals/webhelp/edge1030/EN-US/GUID-A8716C0B-B267-4C42-B45F-B9C7928BCA19.html)).

| Zone | % of max HR | Garmin's description |
| --- | --- | --- |
| 1 | 50-60 | Relaxed, easy pace |
| 2 | 60-70 | Comfortable, conversation possible |
| 3 | 70-80 | Moderate, harder to talk |
| 4 | 80-90 | Fast, a bit uncomfortable |
| 5 | 90-100 | Sprinting pace, not sustainable |

Coggan's own heart-rate levels are % of threshold HR, not max HR ([Coggan](https://www.trainingpeaks.com/learn/articles/power-training-levels/)), so they cannot be used here; the brief settled zones as % of max HR.

**Limits of % of max HR.** Research. In 50 experienced cyclists, "fixed percentages of HRmax and blood lactate thresholds exhibited wide individual differences" against the first ventilatory threshold and maximal fat oxidation ([Meixner et al. 2025, Transl Sports Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/)). Research uses three zones split at the first and second thresholds ([Stöggl and Sperlich 2015, Front Physiol](https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/)); its "zone 2" is between the thresholds, not Garmin's easy zone 2. So the coach treats HR zones as approximate, and always names the system: Power Z2 or HR Z2, never Garmin Z2, and never a research zone without saying so (the brief's house rule).

**Zone tables on dated values.** Each activity uses the FTP and max HR in force that day, so past zones never move when a value changes (v1 rule, kept in the brief).

## FTP: tests and suggestions

The coach suggests a test or a new FTP only from a recognised test or a truly maximal effort in a ride; the athlete accepts or declines, and nothing changes by itself.

### Recognised tests

| Test | Protocol | FTP | Grade and source | Known bias |
| --- | --- | --- | --- | --- |
| 20-minute | Warm-up, then one 20-minute self-paced all-out effort | 95% of its average power | Method owner ([Carmichael, TrainRight](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/); [Moore, TrainingPeaks](https://www.trainingpeaks.com/blog/the-physiology-of-ftp-and-new-testing-protocols/)) | Fits about 50-60% of riders; Moore's riders ranged 86-96% of 20-minute power; depends on pacing |
| 8-minute | Two 8-minute all-out efforts, 10 minutes easy between | 90% of the higher | Method owner ([Carmichael](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/)) | May overestimate; too short for very fit riders |
| Ramp | Steps rising each minute to exhaustion (CTS describes 100 W + 20 W a minute) | 75% of best 1-minute power (TrainerRoad); 75% of final step (CTS) | Method owner ([TrainerRoad](https://support.trainerroad.com/hc/en-us/articles/360003910912-How-to-Test-With-the-Ramp-Test); [Carmichael](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/)) | Overestimates riders with big anaerobic capacity; needs a smart trainer |
| Critical power | 3, 7 and 12-minute all-out efforts, 30 minutes rest between; CP from power vs 1/time | CP (not FTP) | Research ([Karsten et al. 2015, Eur J Appl Physiol](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/)) | CP within about 5% of lab values; not interchangeable with FTP |
| Long test (Empirical Cycling) | 10 minutes just under the target, then hold the target to exhaustion | Average of the whole test | Coaching practice ([Moore, TrainingPeaks](https://www.trainingpeaks.com/blog/the-physiology-of-ftp-and-new-testing-protocols/)) | Evidence is the coach's own athletes only |

**How good is the 20-minute test.** Research. Against maximal lactate steady state in 15 cyclists, 95% of 20-minute power had a bias of 1.4% ± 9.2% and a typical error of 4.7%, better in well-trained (3.0%) than trained riders (6.4%) ([Borszcz et al. 2019, IJSPP](https://pubmed.ncbi.nlm.nih.gov/30676826/)). Against critical power in 17 cyclists the means were close (CP 256, FTP 249 W) but limits of agreement were −19 to 33 W, so the authors say not to use them interchangeably ([Karsten et al. 2021, Front Physiol](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862708)). A 20-minute time trial was highly repeatable (ICC .99) in 8 trained men ([IJSPP 2019](https://pubmed.ncbi.nlm.nih.gov/29809063/)). A review advises against single-effort predictions such as FTP when structured multi-effort testing is possible ([Leo et al. 2022, Eur J Appl Physiol](https://research.birmingham.ac.uk/en/publications/power-profiling-and-the-power-duration-relationship-in-cycling-a-/)).

Recommendation: the coach offers the 20-minute test by default (one effort, no smart trainer needed, best studied), and the CP test to an athlete who wants more precision. One FTP method per athlete stays fixed, because each test gives a slightly different number.

### Suggesting a new FTP from rides

Each signal below rests on a definition or a study. The coach suggests; the athlete decides.

1. **FTP looks too low.** Method owner, by definition: one hour at FTP is TSS 100 ([TrainingPeaks Help](https://help.trainingpeaks.com/hc/en-us/articles/204071944)), so a ride or part of a ride of 60 minutes or more with IF above 1.0 means FTP is set too low. Stride rechecks its FTP the same way: "You'll go and do an hour ride and get 110 TSS. We know that's not physically possible" ([Rouleur interview](https://rouleur.cc/blogs/desire-journal/alex-dowsett-launches-stride)).
2. **A maximal 20-minute effort in a ride.** If the athlete confirms a ride effort was all-out and steady, 95% of it is a test result under the 20-minute protocol above.
3. **Best efforts across rides.** Research. Best 3, 7 and 12-minute powers taken from training and racing files gave CP with reliability comparable to a field test ([Karsten et al. 2015](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/)). In 27 professionals, best efforts of 5 minutes or more from files matched time trials in the competition period but not in the preparatory period; "when only training data are available" specific tests may be needed ([Pallarés et al. 2022, IJSPP](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4)). So file-based figures are shown to the coach as evidence for suggesting a test, not as a new FTP.
4. **FTP may have dropped.** No ride can prove a lower FTP, because an easy ride is not a maximal one. After a long break or illness the coach suggests a test; it never lowers FTP from ordinary rides (v1's rule, kept). Detraining is real: VO2 max fell about 3.9% on average after up to 30 days off and about 9.4% after longer breaks, less when some training continued ([Zheng et al. 2022, BioMed Res Int](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/)).

**How often to test.** Unknown. No source opened gives a research-based retest interval. The coach suggests a test when one of the signals above appears, not on a timer.

## Max HR: tests and suggestions

Max HR is measured, never predicted from age: the coach suggests a new value when a recorded ride shows a higher heart rate, or suggests a test.

**Why not an age formula.** Research. In a large active population, 220 − age was right on average but missed by up to about 9 bpm in some age groups, and the paper cites a standard error of about 7-12 bpm for individuals; the authors advise measuring max HR with a maximal test when it is used to set training zones ([Lach et al. 2021, Front Physiol](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801)). This also keeps the coach from using age, as v1's rules required.

**Recognised tests.** Research.

| Test | What it is | Source |
| --- | --- | --- |
| Incremental test to exhaustion | Load rises in steps until the rider cannot hold it; max HR is the highest value | [Lach et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801) (lab, with criteria such as RPE above 18) |
| Field incremental test | Same idea outdoors: in a velodrome test, max HR matched the lab test (184 against 185 bpm, standard error 9 bpm) | [González-Haro et al. 2007, Br J Sports Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC2465234) |
| Hard training or racing | Highest HR seen in hard intervals or races; in 20 runners it was 12-13 bpm above the lab test | [Semin et al. 2008, J Sports Sci Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761916) |

The ramp FTP test above already runs to exhaustion, so it doubles as a max HR test on a trainer. That is an inference, not a published protocol.

**Suggesting a new max HR from rides.**

1. **Higher HR recorded.** Semin et al. found training and race maxima above the lab value and advise basing zones on them, so a ride that records a sustained HR above the current max is evidence for raising it. The coach asks the athlete to confirm it was a real effort, not a sensor fault.
2. **Sensor spikes.** Unknown: no source opened gives a rule for telling a real peak from a strap or optical spike. Version 1 used the highest 5-second average. Listed in Open points for Antigravity.
3. **Lowering max HR.** Never from rides, for the same reason as FTP: not reaching a value does not show it has fallen. The coach may suggest a test after a long break.

**Max HR sets HR zones and TRIMP.** A wrong max HR shifts every HR zone and every TRIMP, so a change is dated and applies from its start date only.

## Climbs and efforts

Climbs come from the Edge's own ClimbPro record when the file has one, otherwise from Garmin's published ClimbPro rule applied to the recorded elevation; efforts are the ride's best powers at fixed durations plus its laps and workout steps.

### Climbs

**Garmin's rule.** Method owner. A climb is at least 500 m long, averages at least 3%, and has a climb score (length in m × grade in %) of at least the setting's threshold: all climbs 1,500, medium to large 3,500 (default), only large 8,000. Flat or downhill bits do not split a climb while its average stays at 3% or more; a climb that flattens near the top may lose its summit ([Understanding ClimbPro on the Edge V1.7, Garmin forums](https://forums.garmin.com/cfs-file/__key/communityserver-discussions-components-files/403/Understanding-ClimbPro-on-the-Edge-V1.7.pdf)). The 500 m and 3% floor is also in the [Edge 840 manual](https://www8.garmin.com/manuals/webhelp/GUID-16B12CFE-F96E-4DE9-9F5F-8C4A5936D3B9/EN-US/GUID-EBAEC138-B55A-4730-8C10-DF21A40302A9.html).

| Category | Climb score above | Source |
| --- | --- | --- |
| Uncategorised | 1,500 | [Edge 1040 manual](https://www8.garmin.com/manuals/webhelp/GUID-0083D0A0-EA6E-41F0-8207-3F1498875E61/EN-GB/GUID-913F9C1F-7348-4BEB-8382-6699DB1E3DE3.html) |
| Cat 4 | 8,000 | same; Strava uses the same scale ([Strava](https://support.strava.com/en-us/articles/15402015-how-does-strava-categorize-climbs)) |
| Cat 3 | 16,000 | same |
| Cat 2 | 32,000 | same |
| Cat 1 | 64,000 | same |
| HC | 80,000 | same |

**From the file first.** ClimbPro runs on every ride only when its mode is set to Always; otherwise only while following a course ([Edge 1050 manual, Using ClimbPro](https://www8.garmin.com/manuals-apac/webhelp/edge1050/EN-SG/GUID-E1156C94-3763-489D-957A-F80485B2EE05-4248.html)). The FIT file's `climb_pro` message carries approach, start and complete events with position and distance; v1 found on a 2 Dec 2026 copy of JP's Edge files that its climb number and category fields do not pair up across a climb, and paired each start with the next complete by time (v1 `docs/ref/fit-sdk.md`). D3 re-checks this on current files.

**Own detection when the file has none.** Recommendation: apply Garmin's rule above at the "all climbs" threshold (1,500) to the recorded altitude and distance, so climbs mean the same thing with or without ClimbPro. Elevation needs smoothing first; GoldenCheetah counts a rise only after 3 m of change (its default hysteresis, per a [GoldenCheetah developers' thread](https://groups.google.com/g/golden-cheetah-developers/c/uOyggV202qI)). v1 used the same 3 m.

**Short rises below a climb.** Unknown as a published rule. v1 found Hammerhead's Climber uses 400 m and 3% and then dropped the length floor for "rises" by its own choice. Recommendation for 2.0: climbs only by Garmin's rule; short steep rises are left to the coach's reading of efforts below, rather than a home-made threshold.

### Efforts

**Best efforts at fixed durations.** Research and Method owner. The ride's highest average power over set durations (mean maximal power). Coggan's power profile uses 5 s, 1 min, 5 min and FTP as its index points ([Coggan, Power profiling](https://www.trainingpeaks.com/learn/articles/power-profiling/); Coggan calls them proxies, not pure measures); critical power uses 3, 7 and 12 min ([Karsten et al. 2015](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/)); file-based best efforts of 5 minutes or more are reliable indicators, shorter ones less so ([Pallarés et al. 2022](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4)). Recommendation: 5 s, 1, 3, 5, 7, 12, 20 and 60 min, each with its start time and distance into the ride so the athlete can find it in Garmin, and its average HR.

**Laps and workout steps.** From the FIT file as recorded: these are the athlete's or the workout's own intervals, so they need no detection.

**Detecting surges and hard intervals automatically.** Unknown: no published algorithm was found. intervals.icu and Stride detect intervals but do not publish how. Recommendation: not in 2.0. The coach sees best efforts, laps and time in zones, which cover the same ground with sourced methods.

## Training planning methods (for 2.2)

The research supports a simple plan: mostly easy riding with some hard work, progressive load with regular easier weeks, and a two-week taper before a goal; the specific week patterns and ramp rates are coaching practice, not research.

| Topic | What the sources say | Grade and source |
| --- | --- | --- |
| Intensity mix | Elite endurance athletes mostly train pyramidal; over 70% low intensity in most studies; no single best mix identified | Research ([Stöggl and Sperlich 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/)) |
| Polarised vs others | Polarised raised VO2 peak slightly more (SMD 0.24), only in studies under 12 weeks and in highly trained athletes; no advantage in time trial or time to exhaustion | Research ([Oliveira et al. 2024, Sports Med](https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428)) |
| Polarised vs pyramidal | No difference in VO2 max or time trial overall; recreational athletes may gain more VO2 max from pyramidal, competitive ones from polarised | Research ([Rosenblat et al. 2025, Sports Med](https://www.stir.ac.uk/research/hub/publication/2095779)) |
| Block vs traditional periodisation | 12 weeks, load-matched, trained cyclists: no difference in performance; both improved (about 8% in 40-min power) | Research ([Almquist et al. 2022, Front Physiol](https://pmc.ncbi.nlm.nih.gov/articles/PMC8921659)) |
| Taper | About 2 weeks; volume cut 41-60%, intensity and frequency kept | Research ([Bosquet et al. 2007, Med Sci Sports Exerc](https://pubmed.ncbi.nlm.nih.gov/17762369/); [Wang et al. 2023, PLOS ONE](https://pmc.ncbi.nlm.nih.gov/articles/PMC10171681/), which finds tapers up to 21 days effective and 8-14 days best for cycling) |
| Phases | Transition 1-6 weeks, preparation 3-4, base 8-12, build 6-8, peak 1-2, race 1-3 | Coaching practice (Friel's method, [TrainingPeaks annual plan guide](https://www.trainingpeaks.com/learn/articles/the-comprehensive-guide-to-creating-an-annual-training-plan/)) |
| Easier weeks | Three weeks of build then a rest week (3:1), or 2:1 | Coaching practice (same guide) |
| Ramp rate | Fitness (CTL) up about 5-8 points a week for most; over 8 heads to "crash" territory; over 10 only for a week | Coaching practice ([Friel, TrainingPeaks](https://www.trainingpeaks.com/learn/articles/why-ramp-rate-is-an-important-training-metric/), "I've found"); the annual plan guide says 3-8 |
| Load spikes | The acute:chronic ratio does not predict injury; adjust load by the athlete's response under progressive overload | Research ([Impellizzeri et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938)) |
| Breaks | VO2 max falls about 3.9% within 30 days off, about 9.4% after longer; some training during a break reduces the loss | Research ([Zheng et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/)) |

**Two cautions for the app.**

- The TrainingPeaks guide ties 2:1 weeks to athletes "over 40". The project does not coach by age, so the coach chooses 3:1 or 2:1 from how the athlete recovers, and says why.
- Ramp rates are in TSS-scale CTL points. If fitness runs on TRIMP (see above), Friel's numbers do not carry over; the coach uses week-on-week change in the athlete's own load instead. Listed in Open points.

**Choosing the next session from past results.** Unknown as a published method. No source opened gives a rule for progressing a session from the last one (for example, adding interval time). In 2.2 the coach proposes, explains its reasoning against the sources above, and the athlete accepts or declines, as the brief sets out.

**Coaching style.** Research. Autonomy support (giving reasons, offering choices, acknowledging the athlete's view, non-controlling feedback) went with stronger self-driven motivation (ρ = .39) and well-being across 131 samples, in team and individual sports alike ([Mossman et al. 2022](https://selfdeterminationtheory.org/wp-content/uploads/2022/02/InPress_MossmanSlempEtAl_Autonomy.pdf)). The coaching-methods tab asks the coach for this style.

## Other figures the brief names

| Figure | Method | Grade and source |
| --- | --- | --- |
| W/kg | FTP ÷ weight in force that day | Arithmetic; Coggan's profile is in W/kg ([Coggan](https://www.trainingpeaks.com/learn/articles/power-profiling/)) |
| Morning resting HR, HRV, sleep "against your normal" | Today's Garmin measurement beside the athlete's own rolling average; weekly averages and at least 3 readings a week | Research for averaging ([Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188); [Plews 2014](https://openrepository.aut.ac.nz/items/d7b41d29-e92e-4acf-90ea-ed68d84d6c73)); the width of "normal" is an Open point |
| Aerobic efficiency (2.1) | Heart rate at a fixed submaximal load: a fall of about 1% may mark a real gain; day-to-day error about 3% | Research ([Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188)) |
| Best powers (2.1) | Best efforts above, kept over time | As in Climbs and efforts |
| Recent comparable activities | No published method for choosing them | Unknown; recommendation: same sport, the 5 most recent with a similar duration and the same workout or lap pattern, the count kept from v1 |

## Where v1 differed and what was corrected

Each line was checked against the sources opened for this reference.

| v1 | Finding | Now |
| --- | --- | --- |
| TRIMP used one day's resting HR | Resting HR's typical error is about 10% a day; averages of 3-4+ days are needed ([Buchheit 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188)) | 7-day rolling mean, at least 3 readings |
| Load shown as 7 days against a 6-week plain average; no fitness, fatigue or form | The brief asks for fitness, fatigue and form | Exponentially weighted 42/7 days on TRIMP |
| "220 − age errs by about 9 bpm on average" | Right on average overall; up to about 9 bpm in some age groups; 7-12 bpm for individuals ([Lach et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801)) | Wording corrected; age formulas still not used |
| Resting HR and HRV: "baseline of about 4 weeks, 5-8% daily variation", cited to PMC12706116 | That page is a letter on wearables comparison; it does not state a baseline length ([Dial et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12706116/)) | Replaced by Buchheit and Plews |
| Detraining "losses up to about 20%" | Meta-analysis: about 3.9% under 30 days, 9.4% beyond ([Zheng et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/)) | Corrected |
| Power zone 7 starts at 150% of FTP | Coggan gives level 7 no % range; Garmin's defaults not found | Open point |
| Own climbs at 20 m gain and 3% with no length floor; rises at 10 m | No published source for these | Garmin's ClimbPro rule only |
| "Estimated FTP" = 95% of best 20 minutes in 6 weeks | Valid only if the effort was maximal ([Pallarés et al. 2022](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4)) | Shown as evidence for a test, never as an FTP |
| Cycling VO2 max from best 5-minute power per kg | No formula was opened for this reference | Not in 2.0 |
| `coaching-methods.md` written but never sent to the coach | Brief requires it to be sent | Tab 2 of this doc is the text sent |

Kept as v1 had them, now re-sourced: NP's four steps, TSS and IF formulas, Banister's TRIMP constants, Garmin's HR zones, the ClimbPro rule and categories, never lowering FTP from ordinary rides.

## Open points

None needs JP before D3. Each is settled in D3 by a hand check or left out of 2.0; none may be filled with an invented number.

1. **Pauses in NP and TSS.** Sources differ (whole series, moving time, timer time). D3 picks timer time and checks five rides by hand against Garmin Connect's NP and TSS.
2. **Power zone 6/7 edge.** No published value. Check Garmin's default %FTP zones on a fresh Connect account; until then zone 6 is open-ended and zone 7 is not shown.
3. **Start value of fitness and fatigue.** No source gives one. D3 decides whether the history fetched at onboarding is long enough to let them settle, and says so on Home until it is.
4. **Bands for form and ramp rate on TRIMP.** Published bands are on the TSS scale. The coach gets trends and the athlete's own history only.
5. **Max HR spikes.** No published rule for a real peak against a sensor spike. v1 used the highest 5-second average; Antigravity to look for a source.
6. **Load for activities without heart rate.** Session RPE is valid but on another scale; shown beside load, not added, until a source says how to combine them.
7. **Sex for TRIMP.** Needed by the formula; the brief's onboarding form lacks it. D3 adds the field.
8. **TRIMP women's constant.** Peer-reviewed sources give A = 0.86; one 2025 arXiv paper gives 0.64. This reference uses 0.86.
9. **ClimbPro in the FIT file.** v1's finding that climb numbers don't pair up is from a laptop copy of Edge files made on 2 Dec 2026; D3 re-checks.
10. **Width of "normal" for health figures.** Plews uses a smallest worthwhile change but its calculation was not in the pages opened.
11. **No published method found** for: short rises below a climb, automatic interval detection, a retest interval for FTP, progressing a session from the last one, choosing comparable rides. The coach reasons about these openly instead of the app applying a threshold.

## Sources

All opened on 10 Dec 2026. Grouped by grade.

**Research**

- [Almquist et al. 2022, Front Physiol: block vs traditional periodisation](https://pmc.ncbi.nlm.nih.gov/articles/PMC8921659)
- [Bosquet et al. 2007, Med Sci Sports Exerc: taper meta-analysis](https://pubmed.ncbi.nlm.nih.gov/17762369/)
- [Borszcz et al. 2019, IJSPP: FTP vs MLSS](https://pubmed.ncbi.nlm.nih.gov/30676826/)
- [Buchheit 2014, Front Physiol: monitoring with HR measures](https://pmc.ncbi.nlm.nih.gov/articles/PMC3936188)
- [Ceddia, Bondell and Taylor 2025, arXiv: fitness-fatigue model and tapering](https://arxiv.org/html/2505.20859v1)
- [Cejuela Anta and Esteve-Lanao 2011, J Hum Sport Exerc: Banister TRIMP](https://www.redalyc.org/pdf/3010/301023466003.pdf)
- [Dial et al. 2025, Physiol Rep: wearables letter](https://pmc.ncbi.nlm.nih.gov/articles/PMC12706116/)
- [González-Haro et al. 2007, Br J Sports Med: field max test](https://pmc.ncbi.nlm.nih.gov/articles/PMC2465234)
- [Haddad et al. 2017, Front Neurosci: session RPE](https://pmc.ncbi.nlm.nih.gov/articles/PMC5673663/)
- [Impellizzeri et al. 2020, J Athl Train: ACWR pitfalls](https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938)
- [IJSPP 2019: 4 and 20-minute time trials](https://pubmed.ncbi.nlm.nih.gov/29809063/)
- [Karsten et al. 2015, Eur J Appl Physiol: CP field testing](https://research.aber.ac.uk/en/publications/validity-and-reliability-of-critical-power-field-testing/)
- [Karsten et al. 2021, Front Physiol: CP vs FTP](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862708)
- [Lach et al. 2021, Front Physiol: max HR prediction](https://pmc.ncbi.nlm.nih.gov/articles/PMC8362801)
- [Leo et al. 2022, Eur J Appl Physiol: power profiling review](https://research.birmingham.ac.uk/en/publications/power-profiling-and-the-power-duration-relationship-in-cycling-a-/)
- [Matomäki et al. 2024, IJSPP: equalising exercise dose](https://jyx.jyu.fi/bitstreams/6f0110b0-7abc-4be0-803d-eb42caa91ca6/download)
- [Meixner et al. 2025, Transl Sports Med: zone 2 variability](https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/)
- [Mossman et al. 2022, Int Rev Sport Exerc Psychol: autonomy support](https://selfdeterminationtheory.org/wp-content/uploads/2022/02/InPress_MossmanSlempEtAl_Autonomy.pdf)
- [Oliveira et al. 2024, Sports Med: polarised meta-analysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428)
- [Pallarés et al. 2022, IJSPP: field-derived maximal power](https://portalcientifico.uah.es/documentos/6369349a2558037fa43f8fc4)
- [Phillips et al. 2025, arXiv: adaptive cardio load](https://arxiv.org/html/2508.11613v2)
- [Plews 2014, PhD thesis AUT: HRV monitoring](https://openrepository.aut.ac.nz/items/d7b41d29-e92e-4acf-90ea-ed68d84d6c73)
- [Rosenblat et al. 2025, Sports Med: intensity distribution network meta-analysis](https://www.stir.ac.uk/research/hub/publication/2095779)
- [Sanders et al. 2017, IJSPP: load methods in cyclists](https://hull-repository.worktribe.com/output/443086/methods-of-monitoring-training-load-and-their-relationships-to-changes-in-fitness-and-performance-in-competitive-road-cyclists)
- [Semin et al. 2008, J Sports Sci Med: max HR training vs lab](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761916)
- [Sørensen et al. 2019, Sports: FTP validity](https://pmc.ncbi.nlm.nih.gov/articles/PMC6835290)
- [Stöggl and Sperlich 2015, Front Physiol: intensity distribution](https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/)
- [Wang et al. 2023, PLOS ONE: taper in endurance athletes](https://pmc.ncbi.nlm.nih.gov/articles/PMC10171681/)
- [Williams et al. 2018, J Sports Sci Med: modelling HRV response](https://pmc.ncbi.nlm.nih.gov/articles/PMC6090397)
- [Zheng et al. 2022, BioMed Res Int: detraining](https://pmc.ncbi.nlm.nih.gov/articles/PMC9398774/)

**Method owner**

- [Coggan, NP, IF and TSS (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/normalized-power-intensity-factor-training-stress/)
- [Coggan, Cycling Power Zones Explained (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/power-training-levels/)
- [Coggan, Power profiling (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/power-profiling/)
- [Epton, Normalized Power (TrainingPeaks coach blog)](https://www.trainingpeaks.com/coach-blog/normalized-power-how-coaches-use/)
- [TrainerRoad, Normalized Power](https://www.trainerroad.com/blog/normalized-power-what-it-is-and-how-to-use-it/)
- [TrainingPeaks Help, TSS explained](https://help.trainingpeaks.com/hc/en-us/articles/204071944)
- [TrainingPeaks Help, Fitness CTL](https://help.trainingpeaks.com/hc/en-us/articles/204071884-Fitness-CTL)
- [TrainingPeaks, TSS vs hrTSS](https://www.trainingpeaks.com/learn/articles/training-with-tss-vs-hrtss-whats-the-difference/)
- [Stephenson, Performance Management Chart (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/what-is-the-performance-management-chart/)
- [intervals.icu fitness guide](https://forum.intervals.icu/t/fitness-page-a-guide-to-getting-started/17702), [load from power (t/1661)](https://forum.intervals.icu/t/how-is-calculated-training-load/1661), [Banister TRIMP thread (t/10200)](https://forum.intervals.icu/t/bannisters-trimp/10200)
- [GoldenCheetah users: ATL and CTL calculation](https://groups.google.com/g/golden-cheetah-users/c/tlfIMDcJab4), [developers: elevation hysteresis](https://groups.google.com/g/golden-cheetah-developers/c/uOyggV202qI)
- [Garmin Edge 1030 manual, HR zones](https://www8.garmin.com/manuals/webhelp/edge1030/EN-US/GUID-A8716C0B-B267-4C42-B45F-B9C7928BCA19.html); [Edge 1040, power zones](https://www8.garmin.com/manuals-apac/webhelp/edge1040/EN-SG/GUID-EFF3643D-5E05-4D5B-91DF-C01C1F20875E-1586.html); [Edge 1040, climb categories](https://www8.garmin.com/manuals/webhelp/GUID-0083D0A0-EA6E-41F0-8207-3F1498875E61/EN-GB/GUID-913F9C1F-7348-4BEB-8382-6699DB1E3DE3.html); [Edge 840, ClimbPro](https://www8.garmin.com/manuals/webhelp/GUID-16B12CFE-F96E-4DE9-9F5F-8C4A5936D3B9/EN-US/GUID-EBAEC138-B55A-4730-8C10-DF21A40302A9.html); [Edge 1050, ClimbPro](https://www8.garmin.com/manuals-apac/webhelp/edge1050/EN-SG/GUID-E1156C94-3763-489D-957A-F80485B2EE05-4248.html); [Understanding ClimbPro V1.7](https://forums.garmin.com/cfs-file/__key/communityserver-discussions-components-files/403/Understanding-ClimbPro-on-the-Edge-V1.7.pdf)
- [Strava, climb categories](https://support.strava.com/en-us/articles/15402015-how-does-strava-categorize-climbs)
- [TrainerRoad, ramp test](https://support.trainerroad.com/hc/en-us/articles/360003910912-How-to-Test-With-the-Ramp-Test)
- [Carmichael, FTP tests (TrainRight)](https://trainright.com/ftp-tests-how-to-perform-20-minute-8-minute-and-ramp-tests/)

**Coaching practice**

- [Moore, FTP physiology and new protocols (TrainingPeaks)](https://www.trainingpeaks.com/blog/the-physiology-of-ftp-and-new-testing-protocols/)
- [Friel, ramp rate (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/why-ramp-rate-is-an-important-training-metric/)
- [Rowe, annual training plan guide (TrainingPeaks)](https://www.trainingpeaks.com/learn/articles/the-comprehensive-guide-to-creating-an-annual-training-plan/)
- [Rouleur, Stride interview](https://rouleur.cc/blogs/desire-journal/alex-dowsett-launches-stride)

**Version 1 (leads only):** [JRyds/cyclotron docs/ref/coaching-methods.md](https://github.com/JRyds/cyclotron/blob/main/docs/ref/coaching-methods.md), commit 1237691.
