# Event types: what changes in training, with sources (17 Dec 2026)

Read-only research for JP. Covers only the app's event types: **Brevet, Sportive or gran fondo, Multi-day tour, Race** (Time trial dropped on JP's word, 17 Dec). Nothing in the repo changed.
"Opened" = I read the page (often through a summarising fetch tool, so key numbers should be re-read before they become coach rules). Practitioner blogs (the list JP pasted from Gemini) are not used as sources.

## 1. What the coach does today
`methods.md` (branch `claude/project-thread-rtr81y`) plans every event the same way: plan back from the date (line 129), taper about two weeks out (line 137), never give an event power target (line 130). The word "specific" appears 0 times. Two current rules would block event-specific training:
- Line 135: never plan more riding minutes in a week than `plan.max_week_ride_minutes` (1.5 x usual, `_plan_part.py` `MAX_WEEK_RIDE_FACTOR`). A brevet or multi-day build needs rides far longer than usual (see 3.3: 300% longer).
- JP's rule: no step under 3 minutes in non-ERG workouts. Road races are decided by short surges (see 3.4).

## 2. What every long event shares (sourced)
| Finding | Source (opened) |
|---|---|
| Power falls late in long efforts: critical power down about 10% after 120 min of heavy cycling (individual range about 1-31%); 6-min power down about 10% after about 4 h. | Hunter, Maunder, Jones, Gallo, Muniz-Pumares 2025, *Exp Physiol* 110(11):1612-24, [PMC12576026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12576026) |
| Work above CP earlier in a ride costs more late power than the same amount of easier work; short (1 s, 15 s) power suffers most. | Hunter 2025 (above); Spragg et al. 2024, *Eur J Sport Sci* 24(4):449-57, [PMC11235642](https://pmc.ncbi.nlm.nih.gov/articles/PMC11235642/) |
| Carbohydrate eaten during the ride reduces the late fall in CP. | Hunter 2025 |
| In amateurs, keeping power late in a long ride separated the more successful riders. Authors suggest race-pace efforts late in sessions, fuelling to delay glycogen running out, and long sessions. | Barsumyan, Soost, Burchard 2025, *Front Sports Act Living* 7:1530162, [link](https://www.frontiersin.org/articles/10.3389/fspor.2025.1530162/full) (14 riders; a lab protocol, not a race) |
| Fuelling: about 60 g carbohydrate an hour up to 2 h, about 90 g an hour for longer, using glucose plus fructose. Gut tolerance can be trained by practising race fuelling in training; human evidence is limited (best study 28 days, 16 cyclists). Review funded by the Gatorade Sports Science Institute. | Jeukendrup 2017, *Sports Med* 47 Suppl 1:101-10, [PMC5371619](https://pmc.ncbi.nlm.nih.gov/articles/PMC5371619) |
| What improves durability is not settled: one review names strength training and both high- and low-intensity endurance training, but says interventions are an open question. | Meixner, Joyner, Sperlich 2025, *J Appl Physiol* (year from page date), [PDF](https://www.fisiologiadelejercicio.com/wp-content/uploads/2025/07/Durability-Fatigability-Repeatability-and-Resilience.pdf); Hunter 2025 |

The app already measures durability (best 5 and 20 min after 10-40 kJ/kg, `methods.md` line 85), so the coach can see whether these sessions work.

## 3. By event type

### 3.1 Sportive or gran fondo
- **Sourced:** everything in section 2 (durability, late efforts, fuelling, gut practice). No study of sportive demands for recreational riders was found.
- **What would change in a plan:** long rides growing towards event duration; some efforts placed late in those rides at the event's climb lengths (needs the climbing field); fuelling practised at event amounts on long rides; durability figures read as the main progress signal.
- **Not sourced:** how close to event distance the longest training ride should get; how climbs should be paced.

### 3.2 Brevet (200 km and longer, often through the night)
- **Sourced:** section 2, plus Tiemeier et al. 2024, *Sports Med Open* 10:48, [PMC11056358](https://pmc.ncbi.nlm.nih.gov/articles/PMC11056358): ultra cyclists train more on volume than intensity (observational); pyramidal intensity only marginally helped in a RAAM study; naps in a race were linked with slower finishes; large energy deficits are common; neck muscle failure ("Shermer's neck") appeared after about 800 km, prevented by stretching and chin support.
- **What would change in a plan:** volume before intensity in the build; the longest rides at the heart of each week; fuelling practice on every long ride; for 600 km and longer, neck and position comfort on long rides.
- **Not sourced:** night riding or sleep-loss practice (only a running study found: Brager 2020, [PMC7347363](https://pmc.ncbi.nlm.nih.gov/articles/PMC7347363)); how long the longest training ride should be.
- **App fix needed:** the draft's distance field caps at 1,000 km; a 1,200 km brevet cannot be entered.

### 3.3 Multi-day tour
- **Sourced:** Faulkner et al. 2025, *J Sci Cycling* 14(1):4, [PDF](https://www.jsc-journal.com/index.php/JSC/article/download/975/840/5444): 16 amateurs riding the full Tour de France route. Daily rides were about 300% longer than their usual training rides (166 km vs 41 km); signs of non-functional overreaching within 4-7 days; average power fell from 156 W on day 1 to 91 W on day 21. Authors advise training blocks of 5-7 days that copy the event's run of days, eating to match the daily demand, and practising fuelling in high-load training. Sargent et al. 2024, *Sports Med Open* 10:39 (pros): recovery (HRV in sleep) was worse after the hardest days.
- **What would change in a plan:** back-to-back long days in training (blocks of several days), each followed by recovery; plan the week's minutes above the usual cap during that block; fuelling practice; reading morning readings day to day during the block.
- **Not sourced:** how many back-to-back days for a 3-, 5- or 7-day tour (the 5-7 day advice is from a 21-day event).
- **App fix needed:** no field for the number of days.

### 3.4 Race (amateur road race)
- **Sourced:** Cesanelli et al. 2026, *Front Physiol* 17:1768076, [link](https://www.frontiersin.org/articles/10.3389/fphys.2026.1768076): amateurs in a stage race spent more time above CP and spread their power evenly, elites saved it for key moments; authors say pacing, tactics and energy management can be learnt (5 riders per group). Spragg 2024: hard earlier work cuts short (1-15 s) power most. Menaspà et al. 2015, *Int J Sports Med*, [PDF](https://zenodo.org/records/895556/files/article.pdf) (pro sprinters): the final 5 minutes held about twice as much time in short bursts as the 5 minutes before.
- **What would change in a plan:** repeated short surges, and some of them late in long rides; coaching on saving efforts (reading where the rider went above CP in a race file, which the app can already see through W' balance).
- **Not sourced:** amateur road race demands (no amateur study with power data found); how many surge sessions a week.
- **Conflict:** short surges break JP's no-step-under-3-minutes rule for non-ERG workouts. JP decides: allow short surges for a race goal outdoors, or keep the rule and accept the gap.

## 4. What this means for the event type field
Event type does change training, so keep it. To use it the coach needs, per type: the rules above; the distance and climbing fields (already in the draft); a number-of-days field for multi-day tours; a higher distance limit for brevets; and an exception to the weekly-minutes cap during an event-specific block.

## 5. Not found or not opened
- No peer-reviewed source gives a per-event training plan for recreational riders. The two coaching books (Friel, *Cyclist's Training Bible*; Allen and Coggan, *Training and Racing with a Power Meter*) have event chapters; only contents pages were opened.
- PubMed pages are blocked here; papers were read through PMC, publisher or repository copies.
- Not opened: Knechtle 600 km nap study (HAL blocked); Springer 2025 multi-day nutrition review (failed); Mujika "The Tour de France, also possible for mortals?" 2024 (PubMed blocked).
