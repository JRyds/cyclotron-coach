# Report: Figure guides check (`origin/gemini/display-fixes`)

- **Date:** 15 Dec 2026
- **Branch checked:** `origin/gemini/display-fixes` at `e1155bd` (read-only via `git show`; no code or templates changed)
- **Files checked:** `cyclotron/web/_history_guides.py`, `cyclotron/web/_history.py`, `cyclotron/web/_home.py`, `cyclotron/web/templates/_history_body.html`, `_history_pop.html`, `_cards.html`, `home.html`, plus calculation code in `cyclotron/science/`, `cyclotron/trends/`, `cyclotron/analysis/`, `cyclotron/health/`, `cyclotron/athletes/`, `cyclotron/dataprofile/`, `cyclotron/coach/`, and `docs/d2/` (`sports-science-reference.md`, `coaching-methods.md`).

All 17 figure pop-out cards are audited below, sentence by sentence for every number, time span, or body/training claim.

---

## 1. FTP (`ftp`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L6 | "Your benchmark power for a steady hard effort of around an hour — it sets your power training zones and paces your workouts." | **Partial (No on workouts).** Power zones use FTP (`science/_zones.py:20,90-111`), and recorded workout steps are scored against it (`science/_execution.py`), but v2.0.5 has no workout builder/planner yet (Milestone 2). | D2 §2–3 (Coggan, TrainingPeaks: 1 h at FTP = 100 TSS); workouts = Milestone 2. | **Reword:** "Your benchmark power for a steady hard effort of around an hour — it sets your seven power training zones." |
| L7 | "Higher means a stronger engine. It moves in steps when you test or accept a coach suggestion rather than jumping ride to ride." | **No.** In v2.0.5, `athletes.add_value(..., "ftp", ...)` is only called from `/setup` (`web/_setup.py:47`) and `/settings/numbers` (`web/_numbers.py:89`). Test-ride auto-setting and FTP coach suggestions (`coach/_schema.py:80`, `coach/_chat.py:135-145`) are not wired up yet. | D2 §1, §10 (future 2.1/M5 behaviour); "stronger engine" is informal. | **Reword:** "Moves in steps only when you update your FTP in Settings, rather than changing ride to ride." |
| L8 | "Set by you at setup or in Settings, by a test ride, or by a suggestion you accepted. Garmin's estimate is never used." | **No** on test ride / accepted suggestion (not yet wired in v2.0.5; only `web/_setup.py:47` and `web/_numbers.py:89` write `ftp`). **Yes** on Garmin (`athletes/_values.py:4`). *(Same wording is in `_history.py:61-62`.)* | D2 intro, §1, §10. | **Reword:** "Set by you at setup or in Settings. Garmin's estimate is never used. Each change shows as a step." |

---

## 2. Estimated FTP from rides (`estimated_ftp`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L11 | "A running estimate of your FTP from your hardest recent rides, shown beside your set FTP as a sense check." | **Yes.** `trends/_days.py:40-45`, `web/templates/home.html:48`. | D2 Decided by JP #2. | **Keep.** |
| L12 | "If this climbs above your set FTP and stays there, it may be time to retest or raise your FTP." | **No (overstates).** Code only computes the series (`trends/_days.py:40-45`); no raise prompt exists in v2.0.5, and D2 §10 says an FTP raise requires a confirmed steady all-out 20-min effort ≥3% above FTP, not an automatic raise from ordinary rides. | D2 §10 (Coggan & Allen; ≥3% v1 Choice), Decided by JP #2. | **Reword:** "Shown beside your set FTP. If it sits well above your set FTP, consider an FTP test." |
| L13 | "95% of your best 20-minute power in the 42 days up to each day. It never overwrites your set FTP automatically." | **Yes.** `trends/_days.py:20-21,40-45` (`EFTP_WINDOW_DAYS = 42`, `EFTP_FACTOR = 0.95` from `science/_protocols.py:6`, `duration_s = 1200` in `trends/_history.py:61-62`). | D2 §10 (Coggan & Allen 95%), Decided by JP #2 (42-day v1 Choice). | **Keep.** |

---

## 3. Critical power (`cp`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L16 | "The highest power you can hold steadily without your legs burning out quickly, paired with W′ (your reserve tank for hard surges above it)." | **Yes** (conceptual; `science/_cp.py:1-8`). | D2 §7 (Karsten 2015; Skiba 2012). | **Reword** (closer to D2 §7): "The highest power you can sustain for a long time without running out, paired with W′ (the fixed reserve of work you can do above it)." |
| L17 | "Higher Critical Power means faster sustained riding; higher W′ means bigger reserves for short climbs and sprints." | **No.** `/history/cp` plots **only CP** (`web/_history.py:65`), not W′. Also higher power does not always mean "faster" (depends on weight/aero). | D2 §7 (CP/W′ definitions); "faster" is **UNSOURCED**. | **Reword:** "Higher Critical Power means more sustained power over long efforts. This chart tracks your saved Critical Power values (W′ is shown on Home)." |
| L18 | "Set from your tests or an accepted result, or estimated from your best efforts across different durations. Each saved change shows as a step." | **No (two mismatches).** (1) `/history/cp` (`web/_history.py:65`) reads only saved `athletes.history(a, "cp")`; it does **not** plot `cp_from_rides` (`analysis/_store.py:9-10,126-143`, 90-day best 3/7/12-min fit), so a rider with only `cp_from_rides` sees a figure on Home (`home.html:52`) and an empty pop-out. (2) No v2.0.5 screen or action writes `kind="cp"` yet. | D2 §7 (Karsten 2015; 90-day `cp_from_rides` Choice). | **Reword:** "Shows your saved Critical Power values as steps. When none is saved, Home shows a 90-day estimate from your best 3, 7 and 12-minute efforts; that estimate is not plotted here." |

---

## 4. Max HR (`max_hr`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L21 | "The highest heart rate your heart can reach — it anchors your five heart-rate training zones." | **Yes.** `science/_zones.py:19,21,45-71` (5 zones at 50/60/70/80/90% of `max_hr`). | D2 §3 (Garmin 5-zone model), §10. | **Keep.** |
| L22 | "Changes very rarely and usually edges down slowly with age, so expect a flat line unless you retest." | **No (age claim + retest only).** Step line changes only when updated in Settings (`web/_numbers.py:89`). Mentioning age breaches `coaching-methods.md:139` ("Never mention age or use it as a reason") and D2 §10 (Lach 2021). Hard rides/races also exceed lab tests (Semin 2008). | **UNSOURCED** in D2 (and breaks D2 no-age rule). | **Reword:** "Usually stays flat as a step line and only changes when you update it in Settings." |
| L23 | "Set by you at setup or in Settings. Your heart-rate zones follow it automatically." | **Yes.** `web/_setup.py:48`, `web/_numbers.py:89`, `science/_zones.py:45-71` (zones in CycloTron follow it; Garmin must be updated manually per `web/_numbers.py:2-3`). | D2 §1, §3, §10. | **Keep** (or append "in the app"). |

---

## 5. Weight (`weight`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L26 | "Your body weight over time — used with power to calculate climbing strength, VO2 max, and late-ride durability." | **No** on "climbing strength" (no such figure in code). **Yes** on VO2 max (`science/_vo2max.py:32-35`), durability kJ/kg (`science/_metrics.py:86-96`), and W/kg (`science/_protocols.py:34-39`, `analysis/_process.py:99`). | D2 §1 (W/kg, Cycling VO2 max, durability in kJ/kg, weight flag). | **Reword:** "Your body weight over time — used with power to work out W/kg, Cycling VO2 max, and durability (kJ/kg)." |
| L27 | "Day-to-day shifts of 0.5–1 kg are normal water changes; follow the dashed 7-day average for the real direction." | **No** on `0.5–1 kg` (not in code; `trends/_markers.py:19` uses `WEIGHT_MIN_CHANGE = 0.01`, i.e. 1%). Dashed 7-day average is `web/_history.py:109-115,127-128` (needs ≥2 weigh-ins in 7 days). | **UNSOURCED** ("0.5–1 kg normal water changes" has no source in D2). | **Reword:** "Single weigh-ins vary from day to day; the dashed 7-day average smooths them out (shown with at least 2 weigh-ins in 7 days)." |
| L28 | "Your weigh-ins synced from Garmin, shown with a dashed 7-day average. Never typed in here." | **Yes.** `athletes/_values.py:188-209`, `web/_history.py:69,109-115,128`. | D2 §1 (JP, 10 Dec). | **Keep.** |

---

## 6. Fitness, fatigue, form (`fitness`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L31 | "Tracks the training you've banked, how tired you are right now, and how fresh your legs are." | **Partial.** Model runs on daily heart-rate TRIMP across **all sports** (`trends/_history.py:51-52`, `science/_load.py:48-58`), not cycling-only ("your legs"). | D2 §4 (TrainingPeaks PMC on TRIMP). | **Reword:** "Tracks your longer-term training load (Fitness), recent load (Fatigue), and the balance between them (Form), across all activities with heart rate." |
| L32 | "Fitness (blue) rises slowly with steady training; Fatigue (amber) reacts fast; Form (green) near zero or positive means fresher legs." | **Partial / No on Form band.** Colours are `--accent` cyan (`#5cd6ff`), `--z4` orange (`#ff9c45`), `--z3` green (`#33dfa5`) (`web/_history.py:123-124`, `style.css:11,15`). D2 §4 explicitly forbids quoting published Form bands on the TRIMP scale. | D2 §4 (42/7 decay rates); "near zero or positive means fresher legs" is **UNSOURCED** on TRIMP (conflicts with D2 §4). | **Reword:** "Fitness (cyan) moves slowly over weeks; Fatigue (orange) reacts quickly to recent days; Form (green) rises when recent load is lighter than your longer-term average and dips during heavier blocks." |
| L33 | "Fitness is your 42-day average daily load, Fatigue is your 7-day average, and Form is yesterday's Fitness minus yesterday's Fatigue." | **No (imprecise).** `science/_load.py:17-18,48-58` uses **exponentially weighted averages** (`FITNESS_DAYS = 42`, `FATIGUE_DAYS = 7`) of daily **TRIMP** starting from 0, not simple averages. Form = yesterday's Fitness − yesterday's Fatigue **Yes** (`_load.py:54`). *(Same imprecision in `_history.py:70-71`.)* | D2 §4 (TrainingPeaks CTL/ATL/TSB on Banister TRIMP). | **Reword:** "Exponentially weighted averages of daily heart-rate load (TRIMP) from your first activity: Fitness over 42 days, Fatigue over 7 days, and Form is yesterday's Fitness minus yesterday's Fatigue." |

---

## 7. Fatigue (`fatigue`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L36 | "How much training stress your body is carrying from the past week." | **Partial.** 7-day exponentially weighted average of daily TRIMP (`science/_load.py:18,56`); carries weight beyond 7 days and uses TRIMP, not TSS ("training stress"). | D2 §4 (TrainingPeaks ATL on TRIMP). | **Reword:** "A short-term weighted average of your daily heart-rate training load (TRIMP)." |
| L37 | "Rises quickly after hard blocks and drops during easy days — high fatigue is normal while building, as long as recovery follows." | **Partial.** Decay speed matches `FATIGUE_DAYS = 7` (`science/_load.py:18,56`); second clause is not checked by code. | Second clause **UNSOURCED** on TRIMP (no "high fatigue" threshold in D2 §4). | **Reword:** "Rises quickly after heavier days and falls quickly on lighter days. Read it against your own history alongside Fitness and Form." |
| L38 | "Your daily training load averaged over about 7 days." | **Partial (imprecise).** Exponentially weighted average (`fatigue += (load - fatigue) / 7`, `science/_load.py:18,56`) of daily TRIMP. | D2 §4. | **Reword:** "A 7-day exponentially weighted average of your daily heart-rate load (TRIMP), updated each day from your first activity." |

---

## 8. Form (`form`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L41 | "How fresh or tired your legs are right now, balancing your banked fitness against recent fatigue." | **Partial.** Uses all-sport daily TRIMP, not legs only (`science/_load.py:54`, `trends/_history.py:51-52`). | D2 §4 (TrainingPeaks TSB on TRIMP). | **Reword:** "The gap between your longer-term load (Fitness) and recent load (Fatigue) coming into each day." |
| L42 | "Slightly negative is normal during a build block; rising toward zero or positive means your legs are freshening up." | **No.** Not checked by code, and D2 §4 explicitly says published Form bands are for TSS and must not be quoted for TRIMP. | **UNSOURCED** on TRIMP (conflicts with D2 §4). | **Reword:** "Dips negative when recent 7-day load sits above your 42-day Fitness, and rises toward or above zero when recent load eases off. Read it against your own history." |
| L43 | "Yesterday's Fitness (42-day average load) minus yesterday's Fatigue (7-day average load)." | **Partial (imprecise).** `science/_load.py:17-18,54-56` uses exponentially weighted averages of TRIMP, not simple averages. | D2 §4. | **Reword:** "Yesterday's Fitness (42-day weighted average TRIMP) minus yesterday's Fatigue (7-day weighted average TRIMP)." |

---

## 9. 7-day load (`load_7d`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L46 | "Total training stress from the last 7 days compared against your usual weekly load." | **Yes** (`trends/_days.py:17-18,25-31`, `web/_history.py:125-126`), though the unit is heart-rate TRIMP, not TSS. | D2 §4, §16. | **Reword:** "Total heart-rate training load (TRIMP) over the last 7 days, plotted against your usual weekly load." |
| L47 | "Staying near or slightly above the dashed usual line builds fitness steadily; sharp spikes above it mean extra fatigue to recover from." | **No.** Not checked by code; D2 §4 & §11 cite Impellizzeri 2020 (no load ratio predicts injury) and give no optimal band above usual load. | **UNSOURCED**. | **Reword:** "Compare the solid line against the dashed usual line to see whether the last 7 days were lighter, close to usual, or heavier than your recent norm." |
| L48 | "The sum of your last 7 days of training load against your usual week (the average of the 6 weeks before)." | **Yes.** `trends/_days.py:17-18,25-31` (`LOAD_DAYS = 7`, `USUAL_WEEKS = 6`; usual load stays blank until 49 days of history exist). | D2 §16 (v1 Choice). | **Keep** (or append "Usual load appears after 49 days of history."). |

---

## 10. Fitness line (`fitness_line`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L51 | "Shows whether your heart is doing less work for the same easy-ride power — the clearest sign your aerobic engine is growing." | **Partial.** Tracks EF + watts at set HR on `endurance`-kind rides (`trends/_aerobic.py`, `trends/_history.py:12,63-68`). "Clearest sign" is not in code or D2. | First half D2 §6 & §16; "clearest sign..." **UNSOURCED**. | **Reword:** "Tracks percentage change in your steady endurance-ride efficiency (watts relative to heart rate) against your baseline." |
| L52 | "Rising percentages mean more watts for the same heart rate on steady rides. Green marks a clear rise; amber flags a dip." | **No (two mismatches).** (1) Dip colour is **red** (`trends/_aerobic.py:123` returns `"red"`, styled `--red-orange` in `style.css:258`), not amber. (2) Green/red colouring is shown **only on the Home card** (`home.html:70`), not in this pop-out (`_history_body.html:20`), and triggers only on a >3% change over 7 days with the last 2 endurance rides agreeing (`trends/_aerobic.py:17-18,111-124`). | D2 §16 (v1 Choice: >3% / 7 days / 2 rides; green/red/grey). | **Reword:** "Higher percentages mean more watts for the same heart rate than your baseline on steady endurance rides. On Home, it turns green after a >3% rise over 7 days (with the last 2 endurance rides agreeing) and red-orange after a >3% drop." |
| L53 | "Compares your recent Efficiency Factor (last 6 steady rides) and watts at your set HR (last 28 days) against your baseline from steady endurance rides." | **Yes.** `trends/_aerobic.py:10,14-16,56-67,85-108` (`EF_RIDES = 6`, `WHR_WINDOW_DAYS = 28`, baseline needs `BASELINE_DAYS = 42` and `BASELINE_MIN_RIDES = 5`, restarts after a marked training break). | D2 §16 (v1 Choices). | **Keep** (or append "Baseline locks after 6 weeks and at least 5 endurance rides."). |

---

## 11. Efficiency factor (`ef`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L56 | "How many watts you produce for each heartbeat on steady endurance rides — a direct measure of aerobic efficiency." | **Partial.** Formula is `NP / avg_hr` (W/bpm, `analysis/_cycling.py:29`, `science/_aerobic.py:15-19`). "Direct measure" overstates it (D2 §6 & §18 note heat, dehydration and fatigue also raise HR). | D2 §6 (TrainingPeaks EF); "direct measure" **UNSOURCED**. | **Reword:** "Normalised Power divided by average heart rate (W/bpm) on rides the data classifies as steady endurance." |
| L57 | "Higher is better. As your aerobic fitness builds, you hold more power at the same heart rate (or the same power at a lower heart rate)." | **Yes** (conceptual). | D2 §6, `coaching-methods.md:81` (TrainingPeaks; Buchheit 2014; Montain & Coyle 1992). | **Reword** (add caveat from D2 §6): "Higher means more power for the same heart rate over time. Read it over several rides, as heat and fatigue also raise heart rate." |
| L58 | "Normalised Power divided by average heart rate, taking the median of your steady endurance rides over 6 weeks." | **No (window mismatch).** `/history/ef` (`web/_history.py:78`) plots `trends_days.ef_6`, which is the median of the **last 6 steady endurance rides** by count (`trends/_aerobic.py:14,65-67`, `EF_RIDES = 6`), **not** a 6-week window. *(Only Home's fallback card uses the 6-week median `ef_6w` from `dataprofile/_parts.py:105,112`; `_history.py:78-79` has the same wording bug.)* | D2 §6 (TrainingPeaks EF) & §16 (last 6 endurance rides, v1 Choice). | **Reword:** "Normalised Power divided by average heart rate, taking the median of your last 6 steady endurance rides on each day." |

---

## 12. Durability (`durability`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L61 | "How much power you can still hold when your legs are already tired late in a long ride — shows how well your endurance holds up." | **Yes.** `science/_metrics.py:86-107`, `trends/_progress.py:43-53`. | D2 §8 (Hunter, Maunder et al. 2025). | **Keep.** |
| L62 | "Higher is better. A rising line means you fade less in the second half of long rides." | **Partial.** `/history/durability` (`web/_history.py:38-40`, `trends/_progress.py:52`) plots absolute 20-min watts (`min20`) after 10 kJ/kg, not % of fresh best or "second half". A rise can reflect higher fresh power or easier early work (D2 §8). | D2 §8 (Hunter, Maunder et al. 2025; Spragg 2024). | **Reword:** "Higher watts mean more 20-minute power held after 10 kJ/kg of prior work. Read it alongside your fresh power and how hard the earlier part of the ride was." |
| L63 | "Your best 20-minute power after 10 kJ/kg of work (roughly 1.5–2 hours of steady riding, adjusted for body weight) on long rides with power." | **No** on `"roughly 1.5–2 hours"` (not in code; real rides in `docs/reports/real-ride-check.md` §3.1 take ~2.5–3 h to reach 10 kJ/kg + 20 min). **Yes** on 20-min power after 10 kJ/kg (`science/_metrics.py:30-31,86-107`, `trends/_progress.py:13,43-53`, needs weight). | 10 kJ/kg & 20-min = D2 §8 (v1 Choice); `"roughly 1.5–2 hours"` = **UNSOURCED**. | **Reword:** "Your best 20-minute power after 10 kJ/kg of work already done in the ride (needs power and a Garmin weigh-in)." |

---

## 13. Cycling VO2 max (`vo2max`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L66 | "An estimate of your body's top oxygen-using capacity on the bike — the ceiling of your aerobic engine." | **Yes.** `science/_vo2max.py:1-26`. | D2 §13 part 9 (Sitko et al. 2021). | **Keep.** |
| L67 | "Higher is stronger. It moves gradually with consistent training and body-weight changes." | **No.** Because it uses a rolling **42-day** best 5-min W/kg (`science/_vo2max.py:19,38-53`), it jumps up on hard 5-min efforts and drops suddenly when an older peak rolls out after 42 days. | **UNSOURCED** (and misleads on rolling-window drops). | **Reword:** "Higher means a stronger best 5-minute W/kg effort in the last 6 weeks. It can drop when an older hard effort passes 6 weeks ago without meaning you lost fitness." |
| L68 | "Estimated from your best 5-minute power per kg in the last 6 weeks (Sitko et al. 2021). Garmin's estimate is never used." | **Yes.** `science/_vo2max.py:17-21,24-53` (`16.6 + 8.87 × W/kg`, `WINDOW_DAYS = 42`, `DURATION_S = "300"`), `trends/_progress.py:56-72`. | D2 §13 part 9 (Sitko et al. 2021, *IJSPP* 17(1): 9–15; 42-day v1 Choice). | **Keep.** |

---

## 14. Resting HR (`resting_hr`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L71 | "Your lowest overnight heart rate — a simple daily check on recovery, illness, and stress." | **No.** `health/_days.py:49` reads Garmin's daily summary `restingHeartRate` (not "lowest overnight", and separate from `overnight_hr` at L54). App does not check for illness or stress. | D2 §9; `"lowest overnight"` inaccurate; `"illness, and stress"` **UNSOURCED** (and `coaching-methods.md:140`: never diagnose). | **Reword:** "Garmin's daily resting heart rate, tracked alongside your 7-day average." |
| L72 | "Lower and steady is a good sign; a jump of several beats above your dashed 7-day average often signals fatigue, poor sleep, or a coming bug." | **No.** App never checks single-day jumps above the 7-day average; its marker checks the **7-day average** above the 28-day 80th percentile for **3 days running** (`trends/_markers.py:11-24,45-63`). | **UNSOURCED** and contradicts D2 §9 (Buchheit 2014: single morning has ~10% error; average at least 3–4 days; never act on one morning). | **Reword:** "Single mornings are noisy on their own — watch the dashed 7-day average over several days against your usual range (shown on Home)." |
| L73 | "Garmin's daily resting heart rate, shown with a dashed 7-day average. Missing days stay blank." | **Yes.** `health/_days.py:49`, `trends/_markers.py:20,90-93` (`READING_MIN_WEEK = 3`), `web/_history.py:84-85,129-133`. | D2 §9. | **Keep** (optionally add "7-day average needs at least 3 readings."). |

---

## 15. HRV overnight (`hrv`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L76 | "The tiny beat-to-beat variation in your overnight heart rate — reflects how well your nervous system is recovering." | **Partial.** Reads `hrv.get("lastNightAvg")` (`health/_days.py:50`). | Nervous-system recovery claim is **UNSOURCED** in D2 (D2 §9 treats overnight HRV simply as a morning recovery reading against the athlete's own usual range). | **Reword:** "Garmin's overnight heart-rate variability average (ms), tracked against your usual range." |
| L77 | "Higher or steady in your usual range means you're absorbing training well; a multi-day drop below your 7-day average can signal stress or fatigue." | **No.** The app's marker compares the **7-day average** against the **28-day usual range** (20th–80th percentile) for 3 days running (`trends/_markers.py:11-24,45-63`), not nights below the 7-day average. Usual range is not drawn on this chart (`web/_history.py:129-133`). | `"absorbing training well"` and `"can signal stress or fatigue"` are **UNSOURCED** in D2 (D2 also explicitly drops Garmin's stress metric). | **Reword:** "Single nights vary — follow the dashed 7-day average over several days against your usual range (shown on Home)." |
| L78 | "Garmin's overnight HRV average for each night, shown with a dashed 7-day average." | **Yes.** `health/_days.py:50`, `trends/_markers.py:90-93` (≥3 readings), `web/_history.py:86-87,129-133`. | D2 §9. | **Keep.** |

---

## 16. Sleep (`sleep`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L81 | "Total time asleep each night — the main engine of training recovery and adaptation." | **Partial.** Reads `sleepTimeSeconds` (`health/_days.py:51`), divided by 3600 (`web/_history.py:88`). | `"main engine of training recovery and adaptation"` is **UNSOURCED** in D2. | **Reword:** "Total time asleep recorded by Garmin each night (sleep stages and Sleep Score are not used)." |
| L82 | "Watch the dashed 7-day average alongside single nights; several short nights in a row blunt recovery even when training load looks modest." | **Partial.** Dashed 7-day average is `web/_history.py:130-133` & `trends/_markers.py:90-93`; marker checks 7-day average below 28-day 20th percentile for 3 days running (`_markers.py:15-16,51-63`). | `"blunt recovery even when training load looks modest"` is **UNSOURCED** as written. D2 §9 cites the 2025 sleep-deprivation meta-analysis (PMC11996801: sleep loss raises perceived effort SMD 0.51 and lowers aerobic endurance SMD −0.76). | **Reword:** "Watch the dashed 7-day average against your usual range (shown on Home). Short sleep can raise how hard riding feels and lower endurance." |
| L83 | "Garmin's recorded sleep time for each night, shown with a dashed 7-day average." | **Yes.** `health/_days.py:51`, `trends/_markers.py:90-93`, `web/_history.py:88,130-133`. | D2 §9. | **Keep.** |

---

## 17. Breathing rate (`breathing`)

| Line (`_history_guides.py`) | Sentence | Matches the code? | Source | Recommendation |
| --- | --- | --- | --- | --- |
| L86 | "How many breaths per minute you take while asleep — usually rock-steady, which makes sudden shifts easy to spot." | **Partial.** Reads `sleep.get("averageRespirationValue")` (`health/_days.py:55`). | `"usually rock-steady, which makes sudden shifts easy to spot"` is **UNSOURCED**. | **Reword:** "Garmin's overnight average breathing rate (breaths per minute), tracked alongside your 7-day average." |
| L87 | "A flat line near your usual range is normal; a sudden upward jump over a night or two can be an early sign of illness or heavy strain." | **No.** App's marker checks the **7-day average** above the 28-day 80th percentile for **3 days running** (`trends/_markers.py:14,24,45-63`), not a 1–2 night jump. | **UNSOURCED** (no illness or "heavy strain" link in D2 §9; `coaching-methods.md:140` forbids diagnosing). | **Reword:** "Watch the dashed 7-day average against your usual range (shown on Home). The coach reads sustained shifts over several nights, not a single night." |
| L88 | "Garmin's overnight average breathing rate for each night, shown with a dashed 7-day average." | **Yes.** `health/_days.py:55`, `trends/_markers.py:90-93`, `web/_history.py:89-90,130-133`. | D2 §9. | **Keep.** |

---

## Templates & pop-out checks

Checked `_history_body.html`, `_history_pop.html`, `_cards.html`, and `home.html`:

- **`_history_body.html:23` (mismatch):** Chart `aria-label` always ends with `"The dated points are listed below."`, even on the 14 non-step figures where `listed` is empty (`web/_history.py:173`) and no table is rendered. Fix: gate that sentence on `{% if listed %}`.
- **`home.html:50-53` (CP mismatch):** Shows `cp_from_rides` with no `"from rides"` label (D2 §7 requires labelling it `"CP from rides"`), and links it to `/history/cp`, which only plots saved `athletes.history(a, "cp")` (`web/_history.py:65`) — yielding an empty chart when only `cp_from_rides` exists.
- **`home.html:69-74` (EF window mismatch):** When `fitness_line` is absent, Home shows `figures.ef` (**6-week median**, `dataprofile/_parts.py:105,112`) and links to `/history/ef`, which plots `trends_days.ef_6` (**last 6 endurance rides**, `trends/_aerobic.py:14,65-67`).
- **`_history_pop.html` & `_cards.html`:** No hardcoded guide claims or numbers.

---

## Short list: all UNSOURCED, mismatched, or unbuilt items

### UNSOURCED claims (remove or replace with D2-sourced wording)
1. **Weight (`_history_guides.py:27`):** "0.5–1 kg are normal water changes" — no source in D2; code uses 1% (`trends/_markers.py:19`).
2. **Durability (`_history_guides.py:63`):** "roughly 1.5–2 hours of steady riding" for 10 kJ/kg — unsourced and contradicts real rides (~2.5–3 h in `docs/reports/real-ride-check.md` §3.1).
3. **Resting HR (`_history_guides.py:71-72`):** "illness, and stress" and "a jump of several beats above your dashed 7-day average often signals fatigue, poor sleep, or a coming bug" — unsourced, conflicts with D2 §9 (Buchheit 2014 single-morning noise) and `coaching-methods.md:140` (never diagnose).
4. **HRV (`_history_guides.py:76-77`):** "reflects how well your nervous system is recovering", "absorbing training well", and "a multi-day drop below your 7-day average can signal stress or fatigue" — unsourced in D2.
5. **Sleep (`_history_guides.py:81-82`):** "the main engine of training recovery and adaptation" and "blunt recovery even when training load looks modest" — unsourced wording (D2 §9 cites the 2025 meta-analysis on RPE and endurance).
6. **Breathing rate (`_history_guides.py:86-87`):** "usually rock-steady, which makes sudden shifts easy to spot" and "a sudden upward jump over a night or two can be an early sign of illness or heavy strain" — unsourced and breaches no-diagnosis rule.
7. **Max HR (`_history_guides.py:22`):** "usually edges down slowly with age" — unsourced in D2 and breaches `coaching-methods.md:139` (never mention age).
8. **Fitness & Form (`_history_guides.py:32,42`):** "Form (green) near zero or positive means fresher legs" / "Slightly negative is normal during a build block" — unsourced on TRIMP; D2 §4 explicitly warns not to quote TSS Form bands for TRIMP.
9. **Fatigue (`_history_guides.py:37`):** "high fatigue is normal while building, as long as recovery follows" — unsourced on TRIMP.
10. **7-day load (`_history_guides.py:47`):** "Staying near or slightly above the dashed usual line builds fitness steadily" — unsourced.
11. **Fitness line (`_history_guides.py:51`), EF (`:56`), CP (`:17`), VO2 max (`:67`):** "clearest sign", "direct measure", "faster sustained riding", "moves gradually with consistent training" — unsourced/imprecise.

### Code mismatches & promises the app does not yet keep
1. **FTP (`_history_guides.py:6-8`, `_history.py:61-62`):** Promises workout pacing (M2), test-ride FTP updates, and accepted coach FTP suggestions (M5) — in v2.0.5 only `/setup` and `/settings/numbers` write `ftp`.
2. **CP (`_history_guides.py:17-18`, `home.html:50-53`):** Claims `/history/cp` shows W′, test/accepted CP, and ride-estimated CP — `/history/cp` plots only saved `athletes_values` CP (not W′, not `cp_from_rides`), and v2.0.5 has no UI/action to save `cp`.
3. **EF (`_history_guides.py:58`, `_history.py:78-79`, `home.html:72-73`):** Guide says "median of your steady endurance rides over 6 weeks", but `/history/ef` plots `ef_6` = median of the **last 6 endurance rides** (`trends/_aerobic.py:14,65-67`), while Home's fallback card shows the 6-week median `ef_6w`.
4. **Fitness line (`_history_guides.py:52`):** Says "amber flags a dip", but code uses `"red"` (`--red-orange`, `trends/_aerobic.py:123`, `style.css:258`), and the green/red colour appears only on Home (`home.html:70`), not in the pop-out.
5. **Fitness / Fatigue / Form (`_history_guides.py:33,38,43`, `_history.py:70-71`):** Calls them "42-day average" / "7-day average" instead of exponentially weighted averages of daily TRIMP (`science/_load.py:17-18,48-58`).
6. **Weight (`_history_guides.py:26`):** Claims weight calculates "climbing strength" — no such figure exists in code (uses are W/kg, VO2 max, durability).
7. **Resting HR (`_history_guides.py:71`):** Calls Garmin's daily resting HR "lowest overnight heart rate" (`health/_days.py:49` reads daily summary `restingHeartRate`, distinct from `overnight_hr` at L54).
8. **Morning markers (`_history_guides.py:72,77,87`):** Describe 1–2 night jumps or drops below the 7-day average, whereas code checks the 7-day average outside the 28-day 20th–80th percentile for 3 days running (`trends/_markers.py:11-24,45-63`), and the chart does not draw the usual range.
9. **Pop-out aria-label (`_history_body.html:23`):** Says "The dated points are listed below." even on the 14 non-step charts where `listed` is empty.
