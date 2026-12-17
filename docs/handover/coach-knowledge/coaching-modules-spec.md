# Coach knowledge as modules, built from training principles (DRAFT 17 Dec 2026, for JP's review)

Supersedes `coach-knowledge-split-17-dec.md`, `events.md` and `planning-rules.md` (same folder). Nothing in the repo has changed.

**What this is.** The coach's instructions split into modules. Each module is loaded only when its trigger fires. Each module has three parts:
- **Coach text**: how to read, explain and word things. Short.
- **Code rules**: what the app works out and enforces. A plan or reply that breaks one is refused and sent back to the coach with the reason (as `_plan_checks.py` does today). Each rule has a CI test.
- **Sources**: never shown to the athlete.

Tags: **[S#]** published source (list at the end), **[JP]** JP's own rule, **[NS]** no source found (wording only, no number).

---

## 1. The five training principles behind every planning module

| Principle | What it means for an amateur with a fixed week | Where it lives |
|---|---|---|
| **Overload and progression** | Fitness only rises if training stress rises over time. Weekly time is fixed by the athlete's life, so stress rises mainly through **effort**: more time in the target zone in the key sessions, and more hard sessions once ready; power targets follow FTP. Gains from intervals rise with the number of sessions, weeks and total work, up to a ceiling [S21; S22]. Progress gradually and by the athlete's response, not by a fixed percentage [S3]. | Module P1 |
| **Specificity** | Training adapts the body to what was trained. Easy volume improves long-effort performance; it cannot replace intensity for high-intensity performance, and the reverse [S18]. So the event decides the mix: long events need long rides and late-ride durability [S8, S9]; races need repeated hard efforts [S10, S13]. | Modules E1-E4 |
| **Recovery** | Adaptation happens when load is absorbed. An easier week every 3rd or 4th week, volume cut 25-35% [S23]; a 2-week taper before an event [S1]; signs of overreaching mean recovery first [S4]. | Modules P1, R1 |
| **Individual response** | Riders differ widely: late-ride power loss after the same work ranged from about 1% to 31% [S8]; fatigue resistance varied rider to rider [S10]; trained riders gain less from intervals than less-trained ones [S21]. So the plan steps up only when this athlete's own readings show the last step was absorbed. | Modules P1, R1 |
| **Reversibility and maintenance** | Fitness falls when training stops, and two sessions a week with some intensity maintains endurance for up to 15 weeks [already in methods.md line 122]. | Modules P1, R2 |

---

## 2. Modules and their triggers

The app picks modules before each call (`_package.system(kind)` today loads everything). A chat thread keeps every module it has loaded, so the cached text only grows within a thread. Trigger inputs already exist in the app: call kind, coach profile goals, `morning` markers, `plan` part, breaks (`trends.BREAK_KINDS`: easy_week, training_break, illness, other), the athlete's latest message.

| Module | Loaded when (trigger) | Holds |
|---|---|---|
| **C0 Core** | every call | who you are, voice, use only figures sent, never list (today methods.md lines 1-5, 39-41, 51-76 de-duplicated, 147-156) |
| **D1 Reading a ride** | ride note, reply on a ride; chat when the message names a ride, interval or efficiency | methods.md 7-37, 43-49, 78-85 |
| **R1 Load, fatigue and recovery** | ride note; every planning call; any `morning` marker on; chat words: tired, sleep, fatigue, recovery, rest, load | methods.md 87-92 |
| **R2 Returning after illness or a break** | a break of kind illness or training_break ended in the last 14 days; chat words: ill, sick, cold, flu, back after | new, section 5 |
| **T1 FTP, CP, max HR and tests** | `plan.ftp_check.on`; a suggestion due; chat words: FTP, test, max HR, CP, zones | methods.md 94-103, 115-117 |
| **F1 Flags** | flag wording call | methods.md 105-111 |
| **S1 Strength and other sport** | coach profile lists strength or another sport; chat words: strength, gym, lift, run, hike | methods.md 123, 136; Methenitis 2018 [S24] |
| **N1 Fuelling on long rides** | planning with any ride over 2 h; durability below the athlete's usual; chat words: eat, food, fuel, gel, carbs, bonk | Jeukendrup [S6, S7]; Hunter [S8] |
| **P1 Planning principles** | every planning call (Plan ahead, plan reply, plan card in a ride note) | section 3 |
| **E1 Sportive or gran fondo** | planning, and the main goal is an event of that type | section 4 |
| **E2 Brevet** | same, type Brevet | section 4 |
| **E3 Multi-day tour** | same, type Multi-day tour | section 4 |
| **E4 Race** | same, type Race | section 4 |
| **O1 Onboarding** | onboarding call | today's onboarding.md |

---

## 3. Module P1: planning principles (corrected 17 Dec after audit `reviews/modules-spec-audit-17-dec.md`)

### The progression check (power and heart rate, RPE confirms)
After each key session the app compares it with the last session of the same kind, same target, same setting (indoor or outdoor):
1. **Power:** was the target held for every interval (execution score, P1.12)?
2. **Heart rate:** at that power, was work-interval HR the same or lower, and did HR drift across the intervals stay the same or less?
3. **RPE (confirmation):** the same or lower for the same work?

**Result:**
- Power held, HR same or lower, RPE same or lower: **step up**.
- Power held but HR or RPE higher: **repeat** the session unchanged.
- Power not held: **step back** to the last session that was held.
- No HR data: power and RPE decide, and the coach says so.

Morning readings are not part of this check. They stay in module R1 for spotting fatigue (a marker on with a second sign still means a lighter day, methods.md line 92).

### What may step, and the most it may step
| What | Ceiling per step | Basis |
|---|---|---|
| Time in zone in a key session | the coach chooses the step; the code allows at most one extra interval a week | cycling interval programmes added at most one interval a week (Turnes; others every 2 weeks, Hommel) in trained cyclists [S29]. No cycling study gives a smaller step for beginners: the progression check is what slows them |
| Number of hard sessions | 1, then 2; never more than 2 a week | Stöggl 2015 |
| Weekly riding time, from the 4-week average to the athlete's stated hours | no fixed number: grows only after a step-up result on long and easy rides (power held, HR and RPE same or lower), size chosen by the coach | progression check (JP) |
| Long ride (event goals) | no fixed number: grows only after a step-up result on the last long ride, size chosen by the coach | progression check (JP) |

Power targets never step: they follow FTP (module T1). While `plan.ftp_check.on` is true, a failed key session counts as "FTP too high", not "not ready".

### Coach text
- Build every plan on the athlete's own week (`plan.available`). Never ask them to find more time.
- Say in one sentence what stepped up, held or dropped, and the reading behind it.
- Every 4th week is easier. Say so when it comes.
- Most riding is easy.

### Code rules (app enforces, CI tests)
| ID | Rule | Basis | CI test |
|---|---|---|---|
| P1.1 | **Ceiling:** no week above the athlete's stated time (onboarding step 2); no ride longer than that day's slot. | [JP] | over stated time refused |
| P1.2 | **Start point:** weekly riding starts at the 4-week average (floor 60 min) and only grows by P1.4. | the athlete's own data | 2 h rider who states 10 h: week 1 above 2 h 6 min refused |
| P1.3 | **Progression check** as above decides step up, repeat or step back. | normal coaching practice: power and HR across sessions, RPE confirms (JP) | each of the three outcomes from test data |
| P1.4 | **One step per check**, within the ceilings above. | S29 | two things stepped refused; more than one extra interval a week refused |
| P1.5 | **Hard sessions:** start at 1 a week; the 2nd only after a step-up result; never more than 2 a week. | Stöggl 2015 (already built) | 2nd hard session without step-up refused; 3rd refused |
| P1.6 | **Base before hard sessions:** no hard session until decoupling on long steady rides is under 5% (methods.md lines 81, 128). | methods.md (sourced in sports-science-reference.md) | hard session with decoupling ≥ 5% refused |
| P1.7 | **Moderate session:** once a hard session is allowed and the week has room, 1 session of 10-14 min efforts at **HR Z4 (about 85% of max HR) or RPE 14-15 of 20**; with ERG, power = the athlete's own average power at HR Z4 in their last moderate session. | S16: intervals of 7 x 10 to 5 x 14 min at RPE 14-15 (about 85% HRmax) raised 15-min power as much as high-intensity ones; HR Z4 = 80-90% of max HR in the app's zones | week with room and no moderate session refused |
| P1.8 | **Easier week:** every 4th week, 65-75% of the last build week, by dropping 1-2 sessions and shortening easy rides; hard sessions kept. The count restarts after an easier week, a recovery block, a holiday (step 4) or a break. When the taper overlaps, the taper replaces it. | 4th week [JP]; 25-35% cut S23 (coaches of endurance sports; road cycling not among them) | 4th week over 75% refused; count reset tested |
| P1.9 | **No step under 3 minutes without ERG.** | [JP] built | exists |
| P1.10 | **Taper:** last 2 weeks before an event cut riding 41-60%; hard sessions kept. | S1 | taper at 70% refused |
| P1.11 | **Gap flag:** if the targets (weekly time, long ride, brevet distance, multi-day block) cannot be reached by the taper within P1.1, the plan carries `event.gap` and the reply must say it. | safety wording, no number | flag set; reply without it refused |
| P1.12 | **Completed:** a key session counts as completed when the app's execution score (`science/_execution.py`, time in target) is at its usual level for this athlete, or ERG completion is full. Workouts with repeated steps have no completion today: fix that first (build task). | app data | completion from test files |
| P1.13 | **Session kinds:** each planned key session stores its kind (long ride, moderate, hard) on the calendar, so "the last session of the same kind" is a lookup, not a guess. | app design | kind stored and found |

New data for P1: `plan.available`, `plan.readiness` (three markers and the result), `plan.last_key_sessions` (by kind), `plan.week_in_block`, `event.*`.

---

## 4. Event modules (specificity)

Each loads for planning when the main goal is an event of that type. A second or third event goal loads its module only when its date falls inside the plan window, and never overrides the main goal's rules. Each adds to P1; P1's rules still apply.

### E1 Sportive or gran fondo
- **Demands:** hours of steady riding with climbs; late-ride power falls with work done, more after hard early riding, less with carbohydrate [S8, S10]; holding late power separated more successful amateurs [S9].
- **Coach text:** keep the early part of long rides easy; place efforts at the length of the event's climbs in the last third of the long ride; practise the event's fuelling on long rides (N1 loads with it); read durability every 2-3 weeks as the progress sign.
- **Code rules:**
  - E1.1 Long ride grows by P1.4 towards the event's riding time, within P1.1; gap flag (P1.11) if not reachable. The coach judges how close to the event's length the longest ride gets, from the event and the athlete's progress; no fixed number. Test: long ride above target refused.
  - E1.2 Through the event build (after the first block), the long ride holds at least one effort in its last third, each 3 minutes or more (P1.9). [S9 "late"]. Test: long ride without late effort refused.
  - Event riding time = distance / athlete's average speed on rides over 2 h in the last 12 weeks. If none, ask. [NS: no default speed]

### E2 Brevet
- **Demands:** very long riding, often into the night; ultra riders train more on volume than intensity [S5]; a RAAM team trained pyramidal, about 63/28/9 [S26]; energy deficits common; neck failure after about 800 km [S5].
- **Coach text:** volume before intensity; the long ride is the heart of each week; ask about neck, hands and saddle after long rides for 600 km and over; never coach sleep loss or night riding as training (no tested method).
- **Code rules:**
  - E2.1 Long rides follow the brevet ladder: no ride above the next step (200, 300, 400, 600 km) until the step below has been ridden; between steps the long ride grows by P1.4 when ready; within P1.1, so if a step does not fit the athlete's longest day, the gap flag (P1.11) is set. Basis: the sport's qualifying series [S27]; practice, not research.
  - E2.2 Intensity mix pyramidal: Above threshold minutes in a week never more than moderate minutes. [S26]. Test: week with more Above threshold than moderate refused.

### E3 Multi-day tour
- **Demands:** many long days in a row; amateurs riding far longer than usual showed overreaching within 4-7 days [S11]; recovery worse after the hardest days [S12].
- **Coach text:** eating to match each day's riding matters most; read the morning readings daily during a block.
- **Code rules:**
  - E3.1 Each build cycle has one block of back-to-back riding days: as many days in a row as the athlete can ride (from their training days), up to the event's days and at most 7, followed by 2 easy or rest days. If the athlete can never ride as many days in a row as the event, the gap flag (P1.11) is set. [S11 5-7 day blocks; S23 1-week blocks]. Test: cycle without block refused; block without 2 easy days refused.
  - E3.2 During a block, a marker on with a second sign ends the block (P1.3 readiness checked daily). Test: next block day refused after marker + second sign.
  - Number of days is required (onboarding field). Missing: planning refused until asked.

### E4 Race
- **Demands:** decided by repeated hard efforts; hard earlier work cuts short power most [S10]; amateurs spend more time above CP than needed and pacing can be learnt [S13].
- **Coach text:** after a race, show where the athlete went above CP (W′ balance) and whether it paid off.
- **Code rules:**
  - E4.1 Through the event build (after the first block), one hard session a week has repeated efforts above threshold of 3 minutes or more (P1.9), some placed late in a long ride. [S10, S9].
  - E4.2 Long ride as E1.1.

---

## 5. Module R2: returning after illness (new)
- **Trigger:** break of kind illness ended in the last 14 days; chat words ill, sick, cold, flu.
- **Coach text:** the first ride back is easy, at about 60-70% of normal effort; check how it feels after 10-20 minutes; build back only when it felt normal; chest pain, breathlessness, dizziness, palpitations, unusual tiredness or a harder effort than usual for the same work mean stop and see a doctor. Never diagnose. [S28]
- **Code rule:** R2.1 After an illness break, no hard session is planned until the athlete has said a first easy ride felt normal (criteria, not days, as S28). Test: hard session before that answer refused. [S28]

---

## 6. How the modules are kept honest in CI
1. **Selector tests:** for each trigger, a test call shows the module is loaded, and a call without the trigger shows it is not (`tests/test_modules.py`, new).
2. **Header check:** every module file starts with its trigger and its rule IDs; CI fails if a module has no trigger or a rule ID has no test.
3. **No untagged numbers:** CI scans module text; any number not followed by a source tag, [JP] or [NS] fails the build (`tools/pr_check.py`).
4. **Word cap per module:** C0 at most 1,300 words; each other module at most 700. [NS: our own guard]
5. **Thread growth:** a chat thread's loaded set never shrinks (test).
6. **Plan checks:** every code rule above has a test in `cyclotron/coach/tests/test_plan_checks.py`.
7. **Nothing lost in the split:** a CI test checks that every rule line of today's `methods.md` and `house.md` appears in exactly one module (or in a list of lines deliberately removed, each with a reason) before the old files are deleted.

---

## 7. Settled and open (17 Dec, running sources removed)
Settled:
1. Progression check on power and HR across sessions, RPE confirms (JP); one step per check; interval ceiling from cycling interval programmes [S29]; power follows FTP.
2. "From 8 weeks out": dropped.
3. Module word caps: technical guard set by Claude.
4. Audit fixes applied.

No hard-coded numbers for weekly time, long-ride growth or long-ride length: all three move only through the progression check, inside the athlete's stated hours (JP, 17 Dec).

## Source caveats
- S29's interval programmes are trained cyclists; no cycling study covers beginners' progression.
- S16 (moderate intervals) was not randomised.

## 8. Onboarding changes (for the onboarding draft)
1. Distance 1-10,000 km. [JP]
2. Multi-day tour: Number of days, required. [JP]
3. Step 2 shows "About X hours a week for training" (the P1.1 ceiling).
4. Event types: Sportive or gran fondo, Brevet, Multi-day tour, Race, Other. Time trial removed. [JP]

## Sources
- S1 Bosquet et al. 2007, Med Sci Sports Exerc (taper; in `sports-science-reference.md`).
- S2-Stöggl Stöggl and Sperlich 2015, Front Physiol 6:295 (in `coaching-coverage-map-16-dec.md`).
- S3 Impellizzeri et al. 2020, J Athl Train 55(9):893-901, https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938
- S4 Meeusen et al. 2013, Eur J Sport Sci 13(1):1-24.
- S5 Tiemeier et al. 2024, Sports Med Open 10:48, https://pmc.ncbi.nlm.nih.gov/articles/PMC11056358
- S6 Jeukendrup 2017, Sports Med 47 Suppl 1:101-10, https://pmc.ncbi.nlm.nih.gov/articles/PMC5371619
- S7 Jeukendrup 2014, Sports Med 44 Suppl 1:25-33.
- S8 Hunter et al. 2025, Exp Physiol 110(11):1612-24, https://pmc.ncbi.nlm.nih.gov/articles/PMC12576026
- S9 Barsumyan et al. 2025, Front Sports Act Living 7:1530162, https://www.frontiersin.org/articles/10.3389/fspor.2025.1530162/full
- S10 Spragg et al. 2024, Eur J Sport Sci 24(4):449-57, https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/
- S11 Faulkner et al. 2025, J Sci Cycling 14(1):4, https://www.jsc-journal.com/index.php/JSC/article/download/975/840/5444
- S12 Sargent et al. 2024, Sports Med Open 10:39, https://link.springer.com/10.1186/s40798-024-00716-6
- S13 Cesanelli et al. 2026, Front Physiol 17:1768076, https://www.frontiersin.org/articles/10.3389/fphys.2026.1768076
- S16 Rønnestad et al. 2025, Eur J Sport Sci 25(11), https://pmc.ncbi.nlm.nih.gov/articles/PMC12575440
- S17 Magalhães et al. 2024, Sports 12(1):17, https://pmc.ncbi.nlm.nih.gov/articles/PMC10820066/
- S18 Matomäki et al. 2024, PLOS ONE, https://www.utupub.fi/bitstreams/e59f4569-4768-4306-852f-396dd42a8b2d/download
- S19 Oliveira, Boppre, Fonseca 2024, Sports Med 54(8):2071-95, https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428
- S21 Rosenblat et al. 2021, Sports Med 51:1687-1714, https://link.springer.com/10.1007/s40279-021-01457-2
- S22 Seiler et al. 2013, Scand J Med Sci Sports 23(1):74-83 (4 x 8 min; `reviews/research-vo2-strength-17-dec.md`).
- S23 Sandbakk et al. 2025, Sports Med Open 11:45, https://d-nb.info/1370370067/34
- S24 Methenitis 2018, Sports 6(4):127, https://pmc.ncbi.nlm.nih.gov/articles/PMC6315763/
- S26 Manunzio et al. 2016, Front Physiol 7:642, https://frontiersin.org/articles/10.3389/fphys.2016.00642/pdf
- S27 Cycling UK 2019, Preparing for the 1,200 km Paris-Brest-Paris, https://www.cyclinguk.org/blog/preparing-1200km-paris-brest-paris
- S29 Norte, Steele, Wright 2023, Int J Strength Cond (14 interval studies in trained cyclists; Turnes, Hommel, Sylta, Hebisz protocols), https://journal.iusca.org/index.php/Journal/article/download/271/336
- S30 Cove et al. 2025, J Sci Med Sport 28:423-434 (41 studies, 797 trained cyclists), https://cdck-file-uploads-global.s3.dualstack.us-west-2.amazonaws.com/trainerroad/original/3X/4/c/4c4615506951980ed84df665545b0fc04dd83829.pdf
- S28 Schwellnus et al. 2022, Br J Sports Med (IOC consensus, acute respiratory illness part 1), https://bjsm.bmj.com/content/early/2022/07/21/bjsports-2022-105759
