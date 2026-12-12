# Report: Real-ride check (D3 §1.5 and §11)

- **Date:** 12 Dec 2026
- **Branch:** `claude/project-thread-rtr81y` (docs-only report; no application code modified)
- **Specs checked:** `docs/d3/technical-design.md` (§1.5, §6, §11), `docs/d2/sports-science-reference.md` (§2, §5–§8), `docs/d2/v1-rules-carried.md` (Part B, Part C)
- **Privacy:** All activity IDs, filenames, dates, locations, athlete identities, and raw personal figures (FTP, weight, HR, absolute watts) are omitted. Only anonymized labels, counts, durations, distances, gradients, ratios, and v2-vs-v1 deltas are reported.

## Summary of findings

1. **v1 figure parity (D3 §1.5): 100% exact on every carried rule.** Across 10 real activities (5 from `m1-diary-test-data/fit/athlete_1/` and 5 longer/hilly/structured rides from the sibling v1 data copy), every carried v1 calculation matched v1's stored database figures bit-for-bit with identical inputs (`0` unintended discrepancies). Every delta between v2 and v1 is an intentional D2 Part B change — except **one indoor NP edge case** found in `SessionData.moving()`.
2. **Own climbs vs ClimbPro (D3 §11): current `science.find_climbs` misses 4 of 12 ClimbPro climbs (67% recall).** Because `cyclotron/science/_climbs.py` evaluates raw 3 m hysteresis turning-point legs without trimming flat approaches, gentle 1–2% run-ins pull leg averages below 3.0% and drop climbs (0/2 found on one rolling ClimbPro ride). Reusing `cyclotron/science/_sections.py`'s flat-end trimming before applying Garmin's 500 m / 3% / 1,500 score filter raises ClimbPro recall to **12/12 (100%)**.
3. **Durability kJ/kg steps (D3 §11): `[10, 20, 30, 40]` is too top-heavy for the real ride dataset.** None of the 4 cycling files in `m1-diary-test-data/fit/athlete_1/` reach 10 kJ/kg (all are 0.8–2.3 kJ/kg). Across all 20 real cycling rides in the v1 dataset (up to 4 h 19 min, 87.5 km, 804 m ascent, 20.5 kJ/kg), `10 kJ/kg` fires on 9/20 rides (5 min) and 7/20 (20 min), `20 kJ/kg` fires on 1/20 (5 min only, 0/20 for 20 min), and `30` / `40 kJ/kg` fire on **0/20** rides. Adding `15 kJ/kg` (and optionally `5 kJ/kg` for 1.5–2.5 h rides) gives meaningful coverage across actual ride lengths.
4. **W′ balance: Skiba 2012 vs v1 differential refill (D3 §6.6, §11):** Under realistic tested CP/W′ (`CP = 100% FTP`, `W′ = 15 kJ`), both models track single surges within ±1–8 percentage points, while diverging by −8 to +16 percentage points on multi-surge rides (Skiba depletes more on repeated surges due to slower fixed-`tau` recovery of ~580–660 s; v1 differential depletes slightly more on single sustained efforts because Skiba's integral decays prior work even while above CP). Under ride-derived `cp_from_rides` (without a CP test), sub-maximal 3/7/12-min training bests underestimate CP (~88% of FTP) and W′ (~8–9 kJ), causing both models to exceed 100% depletion on >50% of rides — confirming D2 §7's safeguard never to silently treat `cp_from_rides` as a tested CP.
5. **Two concrete code findings for Claude's Tuesday review:**
   - **Indoor `SessionData.moving()` NP bug (`cyclotron/analysis/_session.py:44-49`):** On an indoor ride where the trainer/watch recorded `enhanced_speed_mps = 0.0` (not `None`) while pedaling (`power > 0` for 1,191 of 1,260 s), `moving()` discarded 95.5% of the ride's NP windows.
   - **Z2 steady-block 20-minute floor (`cyclotron/science/_aerobic.py:12`):** Across all 20 real rides, **0/20** produced a qualifying Z2 block ≥ 1,200 s (one 20.1 min steady indoor Z2 ride produced a 1,198 s block — 2 s short).

---

## 1. Datasets inspected (read-only)

All checks ran read-only in Python using v2's `cyclotron.fit`, `cyclotron.science`, and `cyclotron.analysis` against the raw `.fit` files and read-only SQLite connections (`mode=ro`) to `m1-diary-test-data/cyclotron.db` and `CycloTron/cyclotron-data/cyclotron.db`. No files or databases were modified.

- **Set A — 5 FIT files from `m1-diary-test-data/fit/athlete_1/`:** The folder contains 25 FIT files in total: **4 cycling rides** (1 outdoor 43.7 min ride, 3 indoor rides of 13.4–20.1 min including 1 scored workout with 5 steps), 20 outdoor walks, and 1 strength session. Because `m1-diary-test-data/fit/athlete_1/` contains only 4 short rides (0.8–2.3 kJ/kg, 0 ClimbPro climbs), Set A evaluates all **4 cycling rides + the longest outdoor walk (88.9 min, 6.5 km, 46 m ascent)** to test both cycling and non-cycling parity.
- **Set B — 5 rich cycling rides from `CycloTron/cyclotron-data/fit/` (v1 archive of Athlete A and Athlete B):** Selected to test the D3 §11 unknowns that Set A cannot exercise: long endurance rides reaching 10–20.5 kJ/kg, rides ≥ 3 h (last-hour durability), outdoor rides with ClimbPro climbs (3–5 climbs/ride), and a 20-step indoor ERG workout.
- **Full-archive sweeps (20 cycling rides across Athlete A and Athlete B):** Used for durability step coverage, all 5 ClimbPro rides (12 ClimbPro climbs), NP moving-seconds behavior, Z2 steady-block coverage, and W′ refill comparisons.

---

## 2. Figure parity with v1 (D3 §1.5)

To separate **formula parity** from **intentional D2 Part B changes**, v2's `analysis` pipeline was run twice per activity: once with the exact same dated inputs v1 used (same FTP, max HR, single-day resting HR, sex, trainer mode, spin-up) and once with v2's 7-day resting HR average (Part B 2) and v2's own NP (Part B 1).

### 2.1 Set A: 5 FIT files in `m1-diary-test-data/fit/athlete_1/`

| Activity | Type / Duration | Carried v1 figures exact?¹ | NP delta (v2 − Garmin) | IF / TSS delta | TRIMP (same RHR / 7d RHR delta) | Best power (shared + new) | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **A1** | Outdoor ride, 43.7 min, 13.2 km | **100% exact** | −1 W | −0.005 / −0.6 | Exact (0.0) / −0.7 | 13/13 exact + 3 new | 3 v1 efforts exact; v2 adds 1 match |
| **A2** | Indoor ride, 20.1 min | **100% exact** | 0 W | −0.001 / 0.0 | Exact (0.0) / −0.7 | 12/12 exact + 3 new | 1 steady Z2 block (1,198 s) exact |
| **A3** | Indoor ride, 13.4 min (3 laps) | **100% exact** | **+9 W**² | +0.084 / +3.7 | Exact (0.0) / −0.1 | 11/11 exact + 3 new | 223 s zero-power end stop excluded from NP² |
| **A4** | Indoor workout, 17.7 min (5 steps) | **100% exact** | +1 W | +0.005 / +0.3 | Exact (0.0) / −0.1 | 11/11 exact + 3 new | Scored execution 84.0% exact |
| **A5** | Outdoor walk, 88.9 min, 6.5 km | **100% exact** | n/a | n/a | Exact (0.0) / −2.4 | n/a | HR zones, 5 s max HR, chest strap (0), 4 sections |

¹ Carried v1 figures checked: `max_hr_5s_bpm`, `chest_strap`, all HR zone seconds, TRIMP (with identical resting HR), `hr_drift_pct`, all Power zone seconds, all shared `best_power` durations, `efforts` (count, kind, start UTC, duration, avg power, % FTP, avg HR), `steady_blocks`, `workout_execution`, `energy_split` (below/above FTP seconds & kJ), and `base` / `suggested_tag` (v2 stores display names for `base`, equivalent to v1's `BASE_KEYS`). Stored bundles already present in `m1-diary-test-data/cyclotron.db` (`processing_version = 4`) also match our read-only v2 `np_w` and `trimp` values identically.

² On **A3**, the Edge timer kept running for 223 s after the rider stopped pedaling (228/229 still seconds had `power = 0 W`, 227/229 had `cadence = 0 rpm`). Excluding stopped windows (D2 §2, intervals.icu rule) raised NP by +9 W relative to Garmin's whole-timer NP (without the moving filter, v2 NP matches Garmin within 0.25 W). Note that TSS still multiplies by full `total_timer_time_s` (D2 §2), which includes those 223 stopped seconds and lifts TSS from 19.2 to 22.9.

### 2.2 Set B: 5 rich cycling rides from the v1 archive

| Activity | Type / Duration / Ascent | Carried v1 figures exact?¹ | NP delta (v2 − Garmin) | IF / TSS delta | TRIMP (same RHR / 7d RHR delta) | Best power (shared + new) | v2 additions & parity extras |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **B1** | Athlete A, outdoor flat, 148.8 min, 51.1 km, 92 m | **100% exact** | 0 W | +0.002 / +0.8 | Exact (0.0) / −0.7 | 15/15 exact + 3 new | 10 efforts, 5 steady blocks exact; 1 CP effort, 1 match |
| **B2** | Athlete B, outdoor hilly, 259.3 min, 87.5 km, 804 m | **100% exact** | −1 W | −0.004 / −2.9 | Exact (0.0) / +8.2 | 16/16 exact + 3 new | 16 efforts, 9 steady blocks, **last-hour durability exact**; 3 ClimbPro |
| **B3** | Athlete B, outdoor rolling, 223.9 min, 79.6 km, 390 m | **100% exact** | 0 W | −0.003 / −1.4 | Exact (0.0) / −3.0 | 15/15 exact + 3 new | 14 efforts, 1 steady block, **last-hour durability exact**; 2 ClimbPro |
| **B4** | Athlete B, outdoor hilly, 218.4 min, 70.4 km, 525 m | **100% exact** | −1 W | −0.005 / −2.3 | Exact (0.0) / +2.4 | 15/15 exact + 3 new | 8 efforts, 2 steady blocks exact; 3 ClimbPro; 2 CP efforts, 2 matches |
| **B5** | Athlete B, indoor ERG workout, 22.4 min (20 steps) | **100% exact** | 0 W | −0.001 / −0.1 | Exact (0.0) / +0.5 | 12/12 exact + 3 new | **ERG completion 79.7% exact**; 2 efforts, 1 steady block exact |

### 2.3 Full 20-ride NP moving-seconds check & indoor bug

Across all **20 cycling rides** in the v1 archive:
- **18/20 rides** match Garmin's FIT `normalized_power_w` within **−1 W to +1 W** (10 exact `0 W`, 8 at `−1 W`, 1 at `+1 W`).
- **1/20 (A3):** `+9 W` from a genuine 223 s zero-power end-of-ride stop (working as designed).
- **1/20 (Athlete B, 21.0 min indoor ride, 0.1 km):** `−2 W` caused by a **real bug in `SessionData.moving()`** (`cyclotron/analysis/_session.py:44-49`):
  - The trainer/watch wrote `enhanced_speed_mps = 0.0` (not `None`) for **1,203 of 1,260 seconds (95.5%)**, even though the rider was actively pedaling (`power > 0 W` on **1,191 of those 1,203 seconds**).
  - Because `moving()` checks `v is None or v * 3.6 >= 1.0` regardless of `self.indoor` or power, it threw away 95.5% of the ride's NP windows. Had speed been `0.0` for the entire indoor ride, `normalized_power()` would have returned `None`.
  - **Recommendation for Claude:** Treat any second with `power > 0` as moving (or on indoor rides use `(power > 0) or (speed >= STILL_KPH)`), so genuine zero-power stops like A3 are still excluded while indoor rides with missing/zero speed keep all pedaling windows.

### 2.4 Z2 steady-block 20-minute floor check (D2 §6)

Across all 20 cycling rides:
- Only **3/20 rides** contained a Power Z2 steady block of ≥ 10 min (`steady_blocks`), with durations of **13.6 min**, **15.1 min**, and **19.97 min (1,198 s)** on A2.
- **0/20 rides** produced a qualifying `z2_blocks` row because `BLOCK_MIN_S = 1200` (`cyclotron/science/_aerobic.py:12`) missed A2's 1,198 s block by 2 seconds, and outdoor rides frequently leave Power Z2 for > 30 s on short rises or coasting. (Not a bug — matches TrainingPeaks' 20-minute rule in D2 §6 — but worth noting that longer steady indoor Z2 rides of ≥ 25–30 min will be needed to populate block-level EF trends.)

---

## 3. Durability kJ/kg steps (D2 §8, D3 §11)

Current thresholds in `cyclotron/science/_metrics.py:30`: `DURABILITY_KJ_PER_KG = [10, 20, 30, 40]` with 5-minute (`300 s`) and 20-minute (`1,200 s`) windows after crossing each threshold.

### 3.1 Coverage across all 20 real cycling rides

*(Evaluated using each athlete's stored weigh-in weight. In v1's database, `cycling_durability` had `0` rows because 16 of 20 rides pre-dated the athletes' first Garmin weigh-in and D2 §1 / C.9.1 never back-fills weight — expected behavior.)*

| Threshold | Rides with ≥ 5 min left after threshold | Rides with ≥ 20 min left after threshold | Typical ride length needed (in this dataset) |
| --- | --- | --- | --- |
| **5 kJ/kg** *(candidate)* | **12 / 20 (60%)** | **12 / 20 (60%)** | ≥ ~1.5–2 h |
| **10 kJ/kg** *(current)* | **9 / 20 (45%)** | **7 / 20 (35%)** | ≥ ~2.5–3 h (2.5 h ride B1 hits 10 kJ/kg with only 0.3 min left) |
| **15 kJ/kg** *(candidate)* | **4 / 20 (20%)** | **4 / 20 (20%)** | ≥ ~3.5–4 h (hits with 60–86 min remaining on B2) |
| **20 kJ/kg** *(current)* | **1 / 20 (5%)** | **0 / 20 (0%)** | ≥ ~4.5+ h (longest ride B2, 4 h 19 min / 804 m, hits 20 kJ/kg at 252.6 min with only 6.7 min left) |
| **30 kJ/kg** *(current)* | **0 / 20 (0%)** | **0 / 20 (0%)** | ~6–7+ h (never reached) |
| **40 kJ/kg** *(current)* | **0 / 20 (0%)** | **0 / 20 (0%)** | ~8–9+ h (never reached) |

### 3.2 `above_cp_kj_per_kg` verification

On the three longest Set B rides (using `cp_from_rides`), v2 cleanly populated `above_cp_kj_per_kg` alongside each durability row:
- **B4** (13.7 kJ/kg total): `10 kJ/kg` (5 min & 20 min) after `0.89 kJ/kg` above CP.
- **B3** (15.0 kJ/kg total): `10 kJ/kg` (5 min & 20 min) after `1.24 kJ/kg` above CP.
- **B2** (20.5 kJ/kg total): `10 kJ/kg` (5 min & 20 min) after `1.19 kJ/kg` above CP; `20 kJ/kg` (5 min only) after `1.83 kJ/kg` above CP.

### 3.3 Recommendation on durability steps

Keep `10, 20, 30, 40` for compatibility with high-output/pro/gran-fondo rides, and **add `15 kJ/kg` (and consider `5 kJ/kg`)** — e.g., `[5, 10, 15, 20, 30, 40]` or `[10, 15, 20, 30, 40]`. For recreational riders whose big weekend rides are 3.5–4.5 hours (~14–21 kJ/kg), `15 kJ/kg` is the highest threshold that reliably yields both 5-minute and 20-minute late-ride readings; without it, every ride from 11 to 21 kJ/kg collapses into a single `10 kJ/kg` bucket.

---

## 4. Own climbs (`science.find_climbs`) vs ClimbPro (D2 §5, D3 §11)

Five outdoor rides in the v1 dataset contain **12 ClimbPro climbs** in total (none of the files in `m1-diary-test-data/fit/athlete_1/` have ClimbPro records). Each ride was evaluated with:
1. **Garmin ClimbPro** from the FIT file (`climb_pro` start/complete events)
2. **v2 `science.find_climbs`** (`cyclotron/science/_climbs.py` — 3 m hysteresis turning points, ≥ 500 m, ≥ 3.0%, score > 1,500)
3. **Prototype: `sections.terrain` + Garmin filter** (`cyclotron/science/_sections.py`'s `steepest()` flat-end trimming on 10 m-spaced moving points, filtered by Garmin's ≥ 500 m, ≥ 3.0%, score > 1,500 rule)

### 4.1 Ride-by-ride comparison (all 5 ClimbPro rides)

| Ride | ClimbPro climb | Length / Gain / Grade / Cat | `find_climbs` result | `sections.terrain` + Garmin filter | Why `find_climbs` missed or differed |
| --- | --- | --- | --- | --- | --- |
| **CP Ride 1** | CP #1 | 6,013 m / +187 m / 3.1% / Cat 3 | Partial (upper 1,571 m / 5.7% / Cat 4 only) | 2 segments: 3,266 m @ 3.0% + 1,545 m @ 5.7% | Mid-climb > 3 m dip splits climb; lower half diluted below 3% without trimming |
| **CP Ride 1** | CP #2 | 1,072 m / +23 m / 2.2% / Uncat | **MISSED** | **Matched** (1,160 m / +35 m / 3.0%) | Raw turning leg 1,203 m @ **2.91%** (< 3.0%) due to flat run-in |
| **CP Ride 1** | CP #3 | 1,824 m / +75 m / 4.1% / Uncat | Matched (1,733 m / 4.5%) + extra 504 m kicker | **Matched** (1,671 m / 4.6%) + 507 m kicker | Close match |
| **CP Ride 2** | CP #1 | 6,012 m / +186 m / 3.1% / Cat 3 | Partial (upper 1,588 m / 5.5% / Cat 4 only) | 2 segments: 3,338 m @ 3.0% + 1,554 m @ 5.6% | Same mid-climb dip + untrimmed lower approach |
| **CP Ride 2** | CP #2 | 1,611 m / +50 m / 3.1% / Uncat | **MISSED** | **Matched** (1,343 m / +48 m / 3.6%) | Raw turning leg stretched to 4,164 m @ **1.96%** by false-flat run-in |
| **CP Ride 2** | CP #3 | 5,800 m / +269 m / 4.6% / Cat 3 | Matched (6,182 m / 4.4% / Cat 3) | **Matched** (5,503 m / +270 m / 4.9% / Cat 3) | Close match |
| **CP Ride 3** | CP #1 | 2,644 m / +75 m / 2.8% / Uncat | **MISSED** | **Matched** (1,810 m / +62 m / 3.4%) | Raw turning leg stretched to 5,750 m @ **2.12%** by false-flat run-in |
| **CP Ride 3** | CP #2 | 1,303 m / +37 m / 2.8% / Uncat | **MISSED** | **Matched** (759 m / +25 m / 3.3%) | Raw turning leg stretched to 3,368 m @ **1.82%** by false-flat run-in |
| **CP Ride 4** | CP #1 | 6,014 m / +188 m / 3.1% / Cat 3 | Split into 2 (2,758 m @ 3.0% + 1,557 m @ 5.7%) | 2 segments: 2,375 m @ 3.4% + 1,514 m @ 5.9% | Mid-climb > 3 m dip splits Cat 3 into two Cat 4 segments |
| **CP Ride 4** | CP #2 | 1,611 m / +47 m / 2.9% / Uncat | Matched (1,678 m / +55 m / 3.3%) | **Matched** (1,661 m / +54 m / 3.3%) | Close match |
| **CP Ride 4** | CP #3 | 5,804 m / +270 m / 4.6% / Cat 3 | Matched (5,828 m / +272 m / 4.7% / Cat 3) | **Matched** (5,475 m / +272 m / 5.0% / Cat 3) | Exact match |
| **CP Ride 5** | CP #1 | 1,454 m / +91 m / 6.3% / Cat 4 | Bloated (2,676 m / +99 m / **3.7%** / Cat 4) | **Matched** (1,606 m / +96 m / **6.0%** / Cat 4) | Untrimmed 1.2 km gentle approach halved apparent grade |

### 4.2 Root cause and recommendation

- **Recall:** Current `science.find_climbs` matched **8/12 (67%)** ClimbPro climbs (0/2 on CP Ride 3) and distorted start/end lengths whenever a climb followed a gentle false flat.
- **Root cause:** `_climbs.py` checks raw consecutive `turning_points` pairs `(p, q)` directly without trimming flat ends. By contrast, `cyclotron/science/_sections.py` already implements `steepest()` with flat-end trimming inside every turning-point leg (`reach = HYSTERESIS_M * 100 / MIN_GRADE_PCT = 100 m`).
- **Fix verified read-only:** Filtering `_sections.terrain()` climbs by Garmin's rule (`length >= 500 m`, `grade >= 3.0%`, `score > 1,500`) raised ClimbPro recall from **8/12 (67%) to 12/12 (100%)** and fixed CP Ride 5's bloated approach (6.0% vs ClimbPro's 6.3%, compared to 3.7% previously).
- **Remaining limitation (minor):** A 3 m hysteresis still splits stepped climbs containing a brief 4–6 m dip (like CP #1 on Rides 1, 2, and 4) into two sub-climbs, whereas Garmin ClimbPro bridges short descents inside a climb. If desired, adjacent climbs separated by a short descent whose combined average stays ≥ 3.0% could be merged in a follow-up, though flat-end trimming alone already eliminates all missed climbs.

---

## 5. W′ balance: Skiba 2012 vs v1 differential refill (D3 §6.6, §11)

Both models were compared across all cycling rides with work above CP:
- **v2 (`cyclotron/science/_cp.py`):** Skiba 2012 integral form with ride-level `tau = 546 × e^(−0.01 × DCP) + 316` s (`spent = spent × e^(−1/tau) + max(0, P − CP)`).
- **v1 (`CycloTron/app/ride_parts.py:276-286`):** Differential form (`balance += (W′ − balance) × (CP − P) / W′` only when `P ≤ CP`).

### 5.1 Comparison under realistic tested CP/W′ (`CP = 100% FTP`, `W′ = 15 kJ`)

Across all 16 rides with ≥ 5 kJ above CP (`tau` ranged from **578 to 658 s**):
- **Single-surge / steady-climb rides (11 of 16 rides):** Both models agree within **±1 to ±8 percentage points** of W′ used. On sustained efforts above CP, v1 differential depletes slightly *more* (−2 to −8 pp) because Skiba's integral form continuously applies `exp(−1/tau)` decay to earlier joules even while power remains above CP.
- **Repeated-surge / rolling rides (5 of 16 rides):** Skiba 2012 shows **+9 to +16 percentage points more** W′ depleted than v1 differential (e.g., 61% vs 45%, 65% vs 53%, 55% vs 43%). This happens because v1's differential time constant `W′ / (CP − P)` drops to ~150–250 s during easy/coasting recovery between surges (refilling 2.5–4× faster than Skiba's ~600–655 s `tau`).
- **Low-point timing:** Identical or within 30 s on 11/16 rides; on 5 long rides with multiple comparable climbs/surges, slower Skiba recovery shifts the cumulative low point to a different surge later or earlier in the ride.

### 5.2 Comparison under `cp_from_rides` (no CP test on file)

Using v2's 3/7/12-minute `cp_from_rides` fit across each athlete's available training rides yielded `CP/FTP ≈ 0.88` and `W′ = 8.0–9.1 kJ` (non-maximal training efforts, exactly as D2 §7 Pallarés 2022 warns). Because the fitted CP and W′ are lower than true capacity:
- Both models reported **> 100% W′ used** (negative balance) on 10–11 of 19 rides (up to **141%** Skiba and **155%** v1 differential).
- Divergence between the two models widened to **−40 to +50 percentage points** because small `W′` (~8–9 kJ) accelerates v1's differential refill (`(CP − P) / W′`) dramatically during coasting.

### 5.3 Verdict on W′ refill

**Keep Skiba 2012 (v2's choice)** — it is the published physiological model in D2 §7 (Skiba et al. 2012), avoids unrealistically fast refill when `W′` is small, and matches v1 differential closely on isolated hard efforts. However, the `cp_from_rides` result reinforces D2 §7's safeguard: ride-derived CP/W′ can easily produce > 100% W′ depletion on rides when the athlete hasn't done maximal 3/7/12-min efforts, so the coach and UI should always distinguish ride-derived CP from tested CP (and encourage a CP test during onboarding).

---

## 6. Checks run and open items for Claude's Tuesday review

### Checks run
- Read-only Python verification against 5 FIT files in `m1-diary-test-data/fit/athlete_1/` and 5 rich rides + 20-ride archive sweep from `CycloTron/cyclotron-data/fit/`.
- Verified no application code was changed (`git status` clean except this report and `docs/HANDOFF.md`).

### Actionable items for Claude (Tuesday 15 Dec)
1. **Fix `SessionData.moving()` for indoor rides (`cyclotron/analysis/_session.py:44-49`):** Do not mark indoor pedaling seconds (`power > 0`) as stopped when `enhanced_speed_mps == 0.0`.
2. **Fix `science.find_climbs` (`cyclotron/science/_climbs.py`):** Apply `_sections.steepest()` flat-end trimming before Garmin's 500 m / 3% / 1,500 score filter so ClimbPro recall rises from 8/12 (67%) to 12/12 (100%).
3. **Review `DURABILITY_KJ_PER_KG` (`cyclotron/science/_metrics.py:30`):** Consider adding `15 kJ/kg` (and optionally `5 kJ/kg`) alongside `[10, 20, 30, 40]` so 3.5–4.5 h rides produce a second late-ride durability point instead of stopping at `10 kJ/kg`.
4. **Keep Skiba 2012 for W′ balance:** Confirmed sensible against v1 differential under tested CP/W′; keep ride-derived `cp_from_rides` clearly labelled as non-tested.
5. **Note on `m1-diary-test-data/fit/athlete_1/`:** Only 4 short cycling rides (0.8–2.3 kJ/kg, 0 ClimbPro) exist there; future regression tests for durability and ClimbPro should continue drawing from the broader v1 archive on JP's machine (kept out of git per D3 §1.5).
