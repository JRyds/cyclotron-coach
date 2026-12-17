> Superseded by coaching-modules-spec.md (17 Dec).

# Coach knowledge file: events (DRAFT 17 Dec 2026, for JP's review)

Loaded only for planning calls when the athlete has an event goal (part of the knowledge split, `drafts/coach-knowledge-split-17-dec.md`).
Every rule is tagged: **[S]** published source (listed at the end, never shown to the athlete), **[O]** our own choice, needs JP's yes, **[JP]** JP's own rule.
Research behind it: `reviews/event-type-research-17-dec.md`.

---

## Part A. Text sent to the coach

### Building towards an event

1. **Work out the gap.** Compare what the event asks with what the athlete rides now: their longest ride in the last 6 weeks against the event's expected riding time, and their usual week against the build target below. Say the gap in one sentence in the first plan reply. [O]
2. **Count the weeks.** Weeks to build = weeks to the event minus the 2-week taper. [S1 for the taper]
3. **Build in blocks.** Two or three build weeks, then an easier week. Chosen by how this athlete recovers. [S2, already in methods]
4. **Each build block steps up.** The app sends `event.week_targets`: a riding-minutes target and a longest-ride target for every week to the event. Plan each week to its target, and never above `event.week_cap`. [O, method in Part B]
5. **Step only when the last step was absorbed.** Before planning the next step up, check the last 7 days: if a morning marker is on with a second sign (load well above usual, RPE above usual for the work, weak feel), repeat the last week's target instead of stepping up, and say why. If it happens twice in a row, plan the easier week early. [S3, S4]
6. **The long ride leads.** The week is built around the long ride. Other rides that week are shorter and easy, except the hard sessions allowed by the hard-session rule. [S5 for volume-first in ultra; O for the rest]
7. **When the gap is too big for the time left,** say so once, plainly, in the first plan reply: what can be reached by the event date, and that the event will feel harder than training. Do not raise the steps to close the gap. [O]
8. **Practise fuelling on every ride over 2 hours** in the build: about 60 g of carbohydrate an hour, building towards about 90 g an hour on rides over 3 hours for events that long, with drinks or food that hold both glucose and fructose. Use the same food and drink planned for the event. [S6, S7]
9. **Durability is the progress sign.** Read `profile` durability (late power after 10-40 kJ/kg) every 2-3 weeks of the build; name it when late power holds better. [S8, already measured by the app]
10. **Taper** as in methods: about 2 weeks, volume cut 41-60%, intensity and frequency kept. [S1]
11. **No step under 3 minutes in non-ERG workouts. No exceptions.** [JP]

### Sportive or gran fondo

12. Longest training ride grows to `event.long_ride_target` (see Part B).
13. Place efforts late in long rides: in the last third, efforts at about the length of the event's main climbs, never under 3 minutes outdoors. With no climbing figure, use 8-20 minute efforts. [S9 for "late"; O for lengths]
14. Hard earlier riding costs more late power than easy riding. On long build rides, keep the early part easy so the late efforts can be done. [S8, S10]

### Brevet (200 km and over)

15. Volume before intensity. At most one session with Above threshold work a week in the last 8 weeks before a brevet; the rest is easy riding and the long ride. [S5 for volume-first; O for "one session"]
16. Longest training ride grows to `event.long_ride_target`.
17. For events of 600 km and over: ask about neck, hands and saddle comfort after each long ride; if neck pain shows on long rides, suggest neck stretching and checking position with a bike fitter. [S5]
18. Never coach sleep loss or night riding as training. If the athlete asks, say there is no tested way to train for it. [S5: naps during races linked with slower finishes; no training study found]

### Multi-day tour

19. Ride blocks of back-to-back days in the build: for an event of N days, blocks reach `event.block_days` (Part B), then two easy or rest days after each block. [S11]
20. During a block, read the morning markers each day. A marker on with a second sign ends the block early. [S3, S12]
21. Tell the athlete that eating to match each day's riding matters most on a multi-day tour: amateurs who rode far longer than their usual rides showed overreaching within 4-7 days. [S11]

### Race (road race)

22. Plan repeated hard efforts of 3 minutes or more above threshold, some placed late in long rides. [S10, S9; 3-minute floor JP]
23. After a race, use the efforts and W′ balance to show where the athlete went above CP and whether it paid off: amateurs spend more time above CP than they need to. [S13]

### Missing facts

24. If `event.distance_km` is missing, ask for it before planning. If `event.days` is missing for a multi-day tour, ask for it. If climbing is missing for a sportive, plan without it and say so. [O]

---

## Part B. Volume method (replaces the 1.5 times cap)

Today: `_plan_part.py` line 15 caps a week at 1.5 x the biggest week of the last 6, floor 60 minutes, and `_plan_checks.py` line 71 refuses plans above it. That number is our own and has no source. It is the only thing between a low recent volume and a huge plan.

What the evidence says about how fast to build:
- No published rule for a weekly increase holds up. The "10% rule" has no support; a trial of 10% against 24% weekly increases (running) found no difference in injury. [S14]
- Spike or ratio rules (acute:chronic) should not be used to limit training. The recommended practice is gradual progression adjusted to each athlete's response. [S3, S4; methods line 90 already forbids ratio warnings]
- A widely used coaching guide (Friel, experience, not research) builds fitness by about 5-8 CTL points a week; it is on the TSS scale, which our TRIMP fitness line does not match, so it cannot be used directly. [S15, practitioner]

So the method is: a fixed ladder from where the athlete is now to where the event needs them, stepped in blocks, checked against their response. The step size is our own choice, kept within the range a trial found no worse than a slower build.

**B1. Start point.** `base_week` = average riding minutes over the last 4 weeks (not the biggest week). `base_long` = longest ride in the last 6 weeks. Floor: 60 minutes a week. [O]

**B2. Event needs.** `event_time` = event distance / the athlete's usual average speed on rides over 2 hours in the last 12 weeks (default 22 km/h for road, used only if there is no ride over 2 hours; the coach says so). [O]
- `long_ride_target`: sportive and race = `event_time`, capped at 6 hours; brevet = 60% of `event_time`, capped at 10 hours; multi-day = the longest planned day. [O, needs JP's yes; no published figure found]
- `peak_week`: 3 x `long_ride_target`, never below `base_week`, and **never above the time the athlete said they have** (onboarding step 2: the sum of time per training day). [O]
- `long_ride_target` is also never above the longest time the athlete gave for one day. [O]
- `block_days` for multi-day: event days, capped at 4. [O; S11 advises 5-7 day blocks for a 21-day event]

**B3. The ladder.** Build weeks to the event (minus the 2-week taper). Every third week is an easier week at 70% of the week before. [O, with S2] The other weeks step up evenly from `base_week` to `peak_week` and from `base_long` to `long_ride_target`.
- The step is limited to **20% a week** over the previous build week. [O, inside the 10-24% range a trial found no worse, S14]
- If 20% steps cannot reach the target in time, the ladder stops where it gets to, and the coach tells the athlete (rule 7).

**B4. Enforcement.** `week_cap` = the ladder's target for that week + 10%. `_plan_checks.py` refuses a plan above `week_cap`, as it refuses today's cap. With no event goal, the cap is `base_week` x 1.2 (the same 20% step). [O]

**B5. Response.** The ladder does not move on by date alone. If rule 5 held a week back, the app shifts the rest of the ladder by one week; if the event is too close for that, the ladder stops lower (rule 7). [O]

**B6. Test (CI).** Tests for the ladder: a rider with 2 h a week and a brevet in 16 weeks never gets a week over 20% above the last; easier week every third week; taper last 2 weeks; held week shifts the ladder. [O]

Worked example (made-up numbers, not JP's data): base 120 min a week, longest ride 90 min, 300 km brevet in 20 weeks, usual 22 km/h, athlete says 8 h a week with one 5 h day. `event_time` 13.6 h, long ride target 60% = 8.2 h but capped at the 5 h day; peak week 3 x 5 h = 15 h but capped at the 8 h available. With 20% steps and every third week easier, the week reaches 8 h in week 11 and the long ride reaches 5 h in week 10 (checked with a short script). The coach says the 300 km will be far longer than the longest training ride.

Without the cap at the athlete's own time, 20% steps from 2 h would reach about 18 h a week by week 17 (checked): the step limit alone is not a safe guard, which is why the athlete's stated time is the ceiling.

---

## Part C. Open choices for JP (each is [O])
1. Step limit of 20% a week (B3).
2. Long-ride targets: sportive/race = event time up to 6 h; brevet = 60% of event time up to 10 h (B2).
3. Peak week = 3 x long ride, capped at the time the athlete says they have (B2).
4. Easier week every third week at 70% (B3).
5. Brevet: one Above threshold session a week in the last 8 weeks (rule 15).
6. Multi-day blocks capped at 4 days (B2).

## Part D. Not found
- No source for: how long the longest training ride should be for any event; how many back-to-back days for a short tour; how many race-effort sessions a week; night riding.
- The two coaching books (Friel; Allen and Coggan) were not read beyond contents; their event chapters may give figures for Part C.

## Sources
- S1 Bosquet et al. 2007, Med Sci Sports Exerc (taper; already in methods, `sports-science-reference.md`).
- S2 Easier week after 2-3 build weeks: already in methods (`sports-science-reference.md`).
- S3 Impellizzeri et al. 2020, J Athl Train 55(9):893-901, https://pmc.ncbi.nlm.nih.gov/articles/PMC7534938
- S4 Meeusen et al. 2013, Eur J Sport Sci 13(1):1-24 (overreaching; in `coaching-coverage-map-16-dec.md`).
- S5 Tiemeier et al. 2024, Sports Med Open 10:48, https://pmc.ncbi.nlm.nih.gov/articles/PMC11056358
- S6 Jeukendrup 2017, Sports Med 47 Suppl 1:101-10, https://pmc.ncbi.nlm.nih.gov/articles/PMC5371619
- S7 Jeukendrup 2014, Sports Med 44 Suppl 1:25-33 (in `coaching-coverage-map-16-dec.md`).
- S8 Hunter et al. 2025, Exp Physiol 110(11):1612-24, https://pmc.ncbi.nlm.nih.gov/articles/PMC12576026
- S9 Barsumyan et al. 2025, Front Sports Act Living 7:1530162, https://www.frontiersin.org/articles/10.3389/fspor.2025.1530162/full
- S10 Spragg et al. 2024, Eur J Sport Sci 24(4):449-57, https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/
- S11 Faulkner et al. 2025, J Sci Cycling 14(1):4, https://www.jsc-journal.com/index.php/JSC/article/download/975/840/5444
- S12 Sargent et al. 2024, Sports Med Open 10:39, https://link.springer.com/10.1186/s40798-024-00716-6
- S13 Cesanelli et al. 2026, Front Physiol 17:1768076, https://www.frontiersin.org/articles/10.3389/fphys.2026.1768076
- S14 Damsted et al. 2018, Int J Sports Phys Ther 13(6) (systematic review incl. Buist RCT), https://www.theinjuryclinic.com.au/wp-content/uploads/2022/03/IS-THERE-EVIDENCE-FOR-AN-ASSOCIATION-BETWEEN-CHANGES-IN-TRAINING-LOAD-AND-RUNNING-RELATED-INJURIES-A-SYSTEMATIC-REVIEW.pdf
- S15 Friel 2015, "The CTL Ramp Rate" (practitioner, experience), https://www.goodreads.com/author_blog_posts/8386404-the-ctl-ramp-rate
