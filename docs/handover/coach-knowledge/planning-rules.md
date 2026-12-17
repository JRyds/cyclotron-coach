> Superseded by coaching-modules-spec.md (17 Dec).

# Planning rules as code, with CI tests (DRAFT 17 Dec 2026, for JP's review)

Replaces `events.md` (same folder) as the build spec. Rules live in code and are tested in CI; the coach's text file keeps only how to explain and word things (Part C).
Tags: **[S]** published source, **[O]** our own choice (needs JP's yes), **[JP]** JP's rule.
Research: `reviews/event-type-research-17-dec.md`, section D (time-limited) and section E (each number checked).

Where the code goes (today's files on `claude/project-thread-rtr81y`): the app works the numbers out in `cyclotron/coach/_plan_part.py` and sends them as `plan.*`; `cyclotron/coach/_plan_checks.py` refuses a plan that breaks one, as it already does for the weekly cap (line 71) and two hard sessions; step rules stay in `cyclotron/calendar/_check_steps.py`. A refused plan goes back to the coach with the reason, as today.

---

## A. Rules the app enforces

| ID | Rule | Number | Basis | CI test |
|---|---|---|---|---|
| R1 | **Time ceiling.** No week has more riding than the athlete's available time (onboarding step 2: sum of time per training day). No ride is longer than that day's time. | athlete's own | [JP] the rider's real week; replaces the 1.5x cap (our own, unsourced) | plan over available time refused; ride longer than that day's slot refused |
| R2 | **Start point.** Weekly target starts at the average riding minutes of the last 4 weeks (floor 60 min). | 4 weeks, 60 min | [O] | rider with 2 h average: first target 2 h, not 6-week max x 1.5 |
| R3 | **Step limit.** A build week is at most 20% more riding than the last build week. | JP: 10%, 24% or none (E2) | no cycling figure; a trial found 10% and 24% weekly increases no different for injury (running, S14); no rule beats "gradual, by response" (S3) | week above the step refused |
| R4 | **Easier week.** Every 4th week is an easier week at 65-75% of the last build week, by dropping 1-2 sessions and shortening easy rides; hard sessions kept. | 3+1 (JP), 65-75% | [S] Sandbakk et al. 2025 (coach practice, 25-35% cut every 3rd or 4th week) | 4th week over 75% refused; no 4th easier week refused |
| R5 | **Hold on fatigue.** If in the last 7 days a morning marker is on with a second sign (load well above usual, RPE above usual for the work, or weak feel), the next week may not step up; two holds in a row bring the easier week forward. | | [S3, S4]; marker and second sign are today's methods line 92 | marker on + high RPE: step-up refused, same-as-last allowed |
| R6 | **Hard sessions.** At most 2 sessions a week with Above threshold work. | 2 | [S] already built (Stöggl & Sperlich 2015) | exists |
| R7 | **No step under 3 minutes without ERG.** | 3 min | [JP] already built (`_check_steps.py` 156-179) | exists |
| R8 | **Taper.** With an event date: the last 2 weeks cut weekly riding 41-60% from the last build week, and keep the hard sessions. | 2 weeks, 41-60% | [S1] Bosquet 2007 (already in methods) | taper week at 70% refused; taper with no hard session refused |
| R9 | **Long-ride target.** With an event goal, the longest ride of each build week steps up toward the target, within R1 and R3. | Sportive/Race: about 70-80% of event riding time; Brevet: next step of the brevet ladder (200, 300, 400, 600 km); Multi-day: longest planned day; never above R1 | running analogue (Fokkema 2020) and brevet practice, see E3 | long ride over target refused; event riding time from distance and athlete's speed on rides over 2 h (default 22 km/h, said to athlete) |
| R10 | **Brevet: volume first.** Brevet build is pyramidal: most riding easy, some moderate, little above threshold; R6 cap of 2 still applies. | pyramidal | [S5]; Manunzio 2016 (RAAM team ~63/28/9) | week with more Above threshold minutes than moderate refused |
| R11 | **Multi-day: back-to-back blocks.** In the build for a multi-day tour, at least one block of consecutive riding days every build cycle, followed by 2 easy or rest days. | block = event days, max 7 | [S11] 5-7 day blocks; Sandbakk 2025 1-week blocks | build cycle with no block refused; block not followed by 2 easy days refused |
| R12 | **Session mix.** When the week has room beyond the long ride and the hard sessions, at least 1 moderate-interval session (10-20 min efforts at about threshold, sweet spot-like); the rest easy. No hour line (none sourced, E6). | | [S16] moderate 10-14 min intervals raised 15-min power as much as high-intensity ones; [S17] pyramidal suited recreational cyclists on about 7.5 h a week; [S18] long easy volume improves long-effort performance but cannot replace intensity| week with room and no moderate-interval session refused |
| R13 | **Gap too big.** If R1-R3 cannot reach the long-ride target by the taper, the plan must carry the flag `event.gap` and the coach's reply must say so (checked by the presence of the flag sentence). | | [O] | ladder short of target: flag set; reply without it refused |
| R14 | **Missing event facts.** Event goal without distance: planning refused until asked. Multi-day without number of days: same. | | [O] | plan with missing distance refused |

R1 makes the "1 hour to 18 hours" case impossible: the ladder can never pass the time the athlete says they have.

## B. Onboarding changes (for the onboarding draft)
1. Distance limit 1-10,000 km (was 1-1,000). [JP]
2. New field for Multi-day tour: Number of days, 2-60. [JP; upper limit O]
3. Step 2 shows the total of the chosen times as "About X hours a week for training", so the athlete sees the number R1 uses. [O]
4. Event type list: Sportive or gran fondo, Brevet, Multi-day tour, Race, Other. Time trial removed. [JP]

## C. What stays in the coach's text (wording only)
- Say the gap between now and the event in one sentence in the first plan reply (R13).
- Long build rides: keep the early part easy so late efforts can be done (S8, S10); place some efforts in the last third of long rides (S9).
- Practise fuelling on rides over 2 h: about 60 g carbohydrate an hour, towards 90 g an hour for events over 3 h, glucose plus fructose, the same food and drink planned for the event (S6, S7).
- Read durability every 2-3 build weeks; name it when late power holds better (S8).
- Brevets 600 km and over: ask about neck, hands and saddle after long rides (S5).
- Multi-day: eating to match each day's riding matters most (S11).
- Race: after a race, show where the athlete went above CP and whether it paid off (S13).
- Never coach sleep loss or night riding as training (no tested method; S5).

## D. What the time-limited research says (new today)
- Polarised against other mixes: no difference in time-trial performance (SMD -0.01); a small VO2peak gain only in highly trained athletes and studies under 12 weeks. Oliveira, Boppre, Fonseca 2024, Sports Med 54(8):2071-95, 17 studies, 437 people, https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428 [S19]
- Moderate-intensity intervals (7x10 to 5x14 min, about 85% HRmax) raised 15-minute power 4.9% against 2.8% for high-intensity intervals (no significant difference) and raised threshold power more. Rønnestad et al. 2025, Eur J Sport Sci 25(11), well-trained cyclists, not randomised, https://pmc.ncbi.nlm.nih.gov/articles/PMC12575440 [S16]
- 16 weeks of pyramidal training (about 60/30/10) in recreational male cyclists on about 7.6 h a week raised power at 4 mmol lactate with a large effect; no control group. Magalhães et al. 2024, Sports 12(1):17, https://pmc.ncbi.nlm.nih.gov/articles/PMC10820066/ [S17]
- High volume of easy riding (6.7 h a week) improved low-intensity performance but could not replace intensity for high-intensity gains; 1.6 h a week of intervals did. Matomäki et al. 2024, PLOS ONE (untrained adults), https://www.utupub.fi/bitstreams/e59f4569-4768-4306-852f-396dd42a8b2d/download [S18]
- Trained cyclists on 6.4-7.5 h a week: polarised beat threshold over 6 weeks (peak power 8% vs 3%). Neal et al. 2013, J Appl Physiol, 12 riders. [S20]
- Interval gains rise with number of sessions and weeks, with a ceiling; trained riders gain about 2%. Rosenblat et al. 2021, Sports Med 51:1687-1714, 29 studies, https://link.springer.com/10.1007/s40279-021-01457-2 [S21]
- **On TrainerRoad's sweet-spot-for-low-volume:** no trial comparing sweet spot to other mixes on low hours was found. What is sourced: moderate (threshold/sweet spot-like) intervals work about as well as high-intensity ones (S16), and pyramidal mixes work for recreational riders (S17, S19). That is the basis for R12; no hour line is used (none sourced).

## E. The six numbers, checked against the literature (17 Dec, second pass)

| # | Number in the draft | What the literature says | Verdict |
|---|---|---|---|
| 1 | Easier week at 70% (R4) | Norwegian world-class coaches cut volume **25-35%** in a recovery week, every 3rd or 4th week, by dropping 1-2 sessions and shortening easy sessions. Descriptive (12 coaches), not a trial; authors say periodisation models are not scientifically verified. Sandbakk et al. 2025, Sports Med Open 11:45, https://d-nb.info/1370370067/34 | **Sourced (coach practice).** Change R4 to: easier week = 65-75% of the last build week, made by dropping 1-2 sessions and shortening easy rides, hard sessions kept. 4th week stays (JP). |
| 2 | 20% weekly step (R3) | No cycling paper gives a step size. Sandbakk 2025 gives none. Impellizzeri 2020 says fixed percentages and ratios should not be used; progress gradually by the athlete's response. The only trial: weekly increases of **10%** and **24%** gave the same injury rate (running, Buist, in Damsted 2018). | **No source for a cycling figure.** Both 10% and 24% have been tested as regimens (running). JP picks one as his own rule, or the step is left to R5 (step only when absorbed) with R1 (own time) as the ceiling. Recommendation: 10%, the more cautious tested value. |
| 3 | Long-ride targets (R9) | No cycling study. Running: marathoners whose longest run was under 25 km (under 60% of the race) finished slower; 30-35 km (about 70-80%) was as good as longer (Fokkema et al. 2020, Scand J Med Sci Sports 30(9):1692-1704, https://pmc.ncbi.nlm.nih.gov/articles/PMC7496388). Brevets: the sport's own qualifying series builds 200, 300, 400, 600 km in one season (Cycling UK, https://www.cyclinguk.org/blog/preparing-1200km-paris-brest-paris). | **Partly sourced, by analogy.** Sportive/Race: longest ride builds to about 70-80% of event riding time (running analogue, labelled). Brevet: the long rides follow the brevet ladder (200 before 300, 300 before 400...), using shorter brevets or rides of that length; sport practice, not research. 6 h and 10 h caps removed (no source); R1 (own time) is the ceiling. |
| 4 | Brevet: 1 hard session a week (R10) | No figure. A RAAM team (2nd place) trained about 15 h a week, pyramidal: about 63% zone 1, 28% zone 2, 9% zone 3 (Manunzio et al. 2016, Front Physiol 7:642, https://frontiersin.org/articles/10.3389/fphys.2016.00642/pdf). Ultra riders favour volume over intensity (Tiemeier 2024). | **"1" has no source; drop it.** Keep the existing 2-a-week cap (R6) and set the brevet mix to pyramidal (most riding easy, some moderate, little above threshold). |
| 5 | Multi-day blocks capped at 4 days (R11) | Faulkner 2025 advises 5-7 day blocks (for a 21-day event). Road cyclists in Sandbakk 2025 use 1-week blocks of dense racing. Rønnestad 2025 used 6 interval sessions in 7 days. | **Cap of 4 has no source; drop it.** Block length = event days, up to 7. |
| 6 | 8-hour line for the session mix (R12) | No study tests a cut-off. Trials behind R12 used riders on about 6.4-7.6 h a week (Neal 2013; Magalhães 2024); a systematic review of trained non-elite cyclists found 7.5-11.7 h a week in studies (Galán-Rioja et al. 2023, IJSPP 18(4)); pyramidal and polarised give the same time-trial result (Oliveira 2024). | **No source for a line.** Recommendation: drop the line. Every athlete gets at least one moderate-interval session a week when hours allow more than the long ride and hard sessions; the rest easy. If JP wants an hour line as his own rule, he sets it. |

What is left that only JP can decide: the weekly step (#2: 10%, 24%, or none). Everything else above is either sourced or dropped.

## Sources
S1 Bosquet 2007 (methods). S2 Friel annual plan guide (`sports-science-reference.md` 227). S3 Impellizzeri et al. 2020, J Athl Train, https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938. S4 Meeusen et al. 2013. S5 Tiemeier et al. 2024, https://pmc.ncbi.nlm.nih.gov/articles/PMC11056358. S6 Jeukendrup 2017, https://pmc.ncbi.nlm.nih.gov/articles/PMC5371619. S7 Jeukendrup 2014. S8 Hunter et al. 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC12576026. S9 Barsumyan et al. 2025, https://www.frontiersin.org/articles/10.3389/fspor.2025.1530162/full. S10 Spragg et al. 2024, https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/. S11 Faulkner et al. 2025, https://www.jsc-journal.com/index.php/JSC/article/download/975/840/5444. S13 Cesanelli et al. 2026, https://www.frontiersin.org/articles/10.3389/fphys.2026.1768076. S14 Damsted et al. 2018 (incl. Buist RCT). S16-S21 in section D.
