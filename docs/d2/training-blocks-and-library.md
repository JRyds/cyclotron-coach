# Training Block Roadmap & Curated Session Library (Design Draft, 18 Dec 2026)

Design companion to `docs/d2/coaching-architecture.md`. Solves two structural gaps in v2.4–v2.5 planning:
1. **Short-horizon amnesia:** Placing only 2 weeks of concrete rides on the Calendar is right for day-to-day execution, but without a stored multi-week **Training Block Roadmap** above it, the coach invents each fortnight in isolation instead of following a coherent **Base → Build → Specificity → Taper** arc.
2. **Inventing workouts from scratch:** Asking the AI to write raw `<workout>` JSON for every session creates structural bugs and inconsistent progressions. Real cycling coaches draw from a small catalog of proven session archetypes with explicit progression ladders.

Tags used below:
- **`[Published]`** — backed by a verified primary cycling source in §6 or `docs/d2/sports-science-reference.md` (never sent to the AI).
- **`[JP choice]`** — practical house rule where no single published cycling figure exists; requires JP's explicit "yes".

---

## 1. Two-tier planning architecture

### Tier 1 — Stored Training Block Roadmap (4–16+ weeks, per athlete & Main Goal)
When an athlete starts a new Main Goal (or finishes a block), the coach proposes a **Training Block Roadmap** (accepted via a standard Accept/Decline card, stored in its own table `coach_roadmaps`, STRICT, scoped to `athlete_id`):

- **Dated Event Goal (`Gran fondo`, `Race`, `Brevet`, `Multi-day`):** Counted backwards from the event date (`[Published]`: Friel annual plan guide):
  - **Taper:** 2 weeks before the event (volume cut 41–60%, intensity and frequency kept) (`[Published]`: Bosquet 2007; Wang 2023).
  - **Specificity / Peak:** 2–4 weeks before Taper — discipline-specific sessions matching the event's demands (`[JP choice]` length scaled to total weeks available).
  - **Build:** 6–8 weeks in full plans, shortened to 4 weeks when fewer weeks remain (`[Published]`: Friel 6–8 weeks; `[JP choice]` 4-week floor), run in 3-week build + 1-week deload mesocycles (or 2+1 for athletes who need more recovery) — progressive threshold, sweet spot, VO2 max, and durability work (`[Published]`: Almquist 2022; Friel).
  - **Base:** Remaining earlier weeks — aerobic endurance (Power Z2) and sub-threshold foundation; advancing to Build when decoupling on long steady rides is consistently < 5% (`[Published]`: Friel).
- **Dated Performance Target (`FTP`, `Best 5-minute power`, `Best 20-minute power`, `Watts at the middle of Power Z2`):**
  - Base → Build → Specificity blocks aimed at that metric, ending with a short freshening week and a **retest** (no 2-week race taper) (`[JP choice]`).
- **Maintenance mode (no dated goal):**
  - Steady 4-week repeating blocks holding current fitness (or alternating Base and Build when the athlete asks to progress), with no peak or taper (`[JP choice]`).

Each week in the stored roadmap holds compact structured metadata (sent to the coach in `plan.roadmap`, ~120 tokens):
- `week_start` (Monday ISO date)
- `phase`: `base` | `build` | `specificity` | `taper` | `deload` | `maintenance` | `retest`
- `block_label`: e.g. `"Build 1"`
- `week_in_block` / `block_weeks`: e.g. `2` of `4`
- `focus`: one-line physiological focus (e.g. `"Aerobic durability + Sweet Spot progression"`)
- `load_direction`: `build` | `hold` | `deload` | `taper`
- `key_archetypes`: 1–2 target session archetypes + target progression level (e.g. `sweet_spot: L2`, `endurance_long: L2`)

### Tier 2 — Rolling 2-Week Calendar Execution (unchanged 2-week Calendar window)
Pressing **Plan ahead** still places concrete sessions only for **this week and next week** (`calendar.window(today)`), because weather, sleep, work, and fatigue change week to week.
- Instead of guessing progressive overload from scratch, the coach reads **Tier 1 (`plan.roadmap`)** alongside the athlete's actual last 6 weeks of riding, morning markers, riding days/time caps, strength/leg-fatigue schedule, and away dates.
- **Adaptation:** If the athlete is ill, takes an unplanned break, or shows sustained fatigue markers, the coach adjusts the 2-week sessions immediately and (when a phase shifts) proposes a roadmap update card.
- **Lifecycle:** Switching Main Goal in Settings supersedes the active roadmap (just like open plan cards), and **Start again** deletes `coach_roadmaps` rows for that athlete (`[JP choice]`).

---

## 2. Curated Parametric Session & Progression Library

Instead of free-handing `<workout>` JSON on every call, the coach selects from a **curated library of 15 cycling session archetypes** (`cyclotron/workouts/_archetypes.py`), each with **4 progression levels (L1 → L4)** and automatic scaling to the day's time cap (`30`–`240+` min) and ERG setting.

**Why ~15 parametric archetypes instead of importing 4,200 `.zwo`/`.mrc` files:**
- Keeps the prompt menu small (~300 tokens) with zero near-duplicates.
- Guarantees every generated workout is structurally valid, respects the athlete's day time cap, and strictly obeys the **non-ERG ≥ 3-minute step rule** (`[JP choice]`) — ERG-only micro-interval archetypes are hidden automatically when `erg != True`.
- Makes progressive overload explicit and trackable (`L1 → L2 → L3 → L4` across a 4-week block).

| Key | Name | Phase(s) | Intensity (% FTP) | Progression Ladder (L1 → L4) | ERG rule | Source / Tag |
|---|---|---|---|---|---|---|
| `recovery_spin` | Easy Recovery Spin | All, Deload | 45–55% (Z1) | 30 / 40 / 45 / 60 min steady | Any | `[Published]` Coggan Z1 (< 55%); `[JP choice]` durations & floor |
| `endurance` | Steady Endurance | Base, Build, Maintenance | 58–72% (Z2) | Scales to day cap (45–150 min) | Any | `[Published]` Coggan Z2 (55–75%), Stöggl & Sperlich 2015; `[JP choice]` sub-band & durations |
| `endurance_long` | Long Aerobic Ride | Base, Build, Specificity (`multi_day`, `brevet`) | 60–72% (Z2) | Progressive duration up to day cap (90–240+ min) | Any | `[Published]` Hunter & Maunder 2025 (durability); `[JP choice]` sub-band & durations |
| `durability_late_tempo` | Endurance + Late Tempo | Build, Specificity (`gran_fondo`, `brevet`, `multi_day`) | Z2 + late 78–86% | Z2 + 1×20 / 2×15 / 1×30 / 2×20 min late | Any | `[Published]` Spragg 2024, Hunter & Maunder 2025; `[JP choice]` steps |
| `tempo_blocks` | Tempo Blocks | Base, Build | 76–87% (Z3) | 2×15 → 2×20 → 3×20 → 2×30 min (5 min easy) | Any | `[Published]` Coggan Z3; `[JP choice]` ladder |
| `sweet_spot` | Sweet Spot Intervals | Base, Build | 88–94% | 3×10 → 3×12 → 3×15 → 2×20 min (5 min easy) | Any | `[Published]` TrainerRoad band (SSR §5); `[JP choice]` ladder |
| `threshold_cruise` | Threshold Intervals | Build, Specificity | 95–100% (Z4) | 3×8 → 3×10 → 4×10 → 2×20 min (5 min easy) | Any | `[Published]` Coggan Z4; `[JP choice]` ladder |
| `over_unders` | Threshold Over-Unders | Build, Specificity (`gran_fondo`, `race`) | 92–95% / 103–106% | 3×9 → 3×12 → 4×9 → 3×15 min (3-min blocks non-ERG; 2/1 min ERG) | Both variants | `[JP choice]` non-ERG 3-min blocks & ladder |
| `vo2_long` | Classic VO2 Max | Build, Specificity | 106–115% (Z5) | 4×4 → 5×4 → 4×5 → 5×5 min (3–4 min easy) | Any | `[Published]` Seiler et al. 2013 (4×4 min), Coggan Z5; `[JP choice]` ladder & rest |
| `vo2_4x8` | Seiler 4×8 min Intervals | Build, Specificity | 102–108% (~90% HRpeak) | 3×6 → 3×8 → 4×6 → 4×8 min (3–4 min easy) | Any | `[Published]` Seiler et al. 2013 (4×8 min at ~90% HRpeak); `[JP choice]` % FTP band, rest & L1–L3 ladder |
| `vo2_short_30_15` | Rønnestad 30/15s | Build, Specificity (`race`) | 115–125% / 50–60% | 2×10 → 3×10 → 3×12 → 3×13 × (30s/15s) | **ERG only** | `[Published]` Rønnestad et al. 2020 (3×13×30s/15s); `[JP choice]` % FTP band & L1–L3 ladder |
| `race_surges` | Threshold + Surges | Specificity (`race`) | 95% + 125% surges | ERG: 3×(3 min + 30s); non-ERG: 3×(3 min Z4 + 3 min Z5) | Both variants | `[JP choice]` |
| `climb_pacing` | Sustained Climb Pacing | Specificity (`gran_fondo`) | 85–95% steady | 2×15 → 2×20 → 3×15 → 2×25 min steady | Any | `[JP choice]` |
| `taper_openers` | Taper Sharpener | Taper | Z2 + short Z4–Z5 | 45–60 min with 3×3 min at 100–105% (4 min easy) | Any | `[Published]` Bosquet 2007 (cut volume, keep intensity); `[JP choice]` steps |
| `field_test` | FTP / CP Field Test | Retest (when signalled) | All-out protocol | Protocol choice (not L1–L4): 20-min FTP, 2×8-min FTP, or 3/7/12-min CP | Any | `[Published]` Coggan & Allen, CTS/Carmichael, Karsten 2015 (SSR §10) |

*(Note: `multi_day` specificity is primarily driven by back-to-back day sequencing of `endurance_long` and `durability_late_tempo` across consecutive riding days rather than a separate single-day workout.)*

**How the coach uses the library:**
- In a `plan` action card, a workout entry can reference `{"archetype": "sweet_spot", "level": 2, "minutes": 60, "name": "...", "notes": "..."}` — the app's Python builder deterministically compiles it into valid `<workout>` steps (warmup + main set + cooldown fitted to `minutes` and `erg`).
- Free-form `<workout>` JSON remains supported as an explicit fallback only when no archetype fits, still validated by `_plan_checks.py`.

---

## 3. Mapping all 8 training principles

Every principle maps explicitly to either deterministic code/library or a coaching module:

| Principle | Where it lives | How it works in CycloTron Coach |
|---|---|---|
| **1. Specificity** | Layer 3 discipline modules (`gran_fondo`, `race`, `brevet`, `multi_day`) + Roadmap Specificity phase | Main Goal selects the discipline module and biases Build/Specificity archetypes toward the event's physiological demands. |
| **2. Progressive Overload** | Tier 1 Roadmap + Session Library L1→L4 ladders + `plan.max_week_ride_minutes` | Progression follows the block's L1→L4 ladder and gradual long-ride growth across build weeks, capped by recent 6-week actual volume. |
| **3. Base Building** | Tier 1 Base phase + `planning_core` | Early block focuses on `endurance` / `endurance_long` (Power Z2); decoupling < 5% on long steady rides signals readiness to move to Build (`[Published]`: Friel). |
| **4. Recovery & Adaptation** | Tier 1 deload weeks + `recovery_and_breaks` module + code spacing rules | Planned easier week every 2–3 build weeks; reactive step-down when morning markers (3 days running) + second sign fire; no hard ride the day after a leg-tiring session. |
| **5. Variation (Periodization)** | Tier 1 Roadmap (`base → build → specificity → taper`) | Shifts training stimulus across 4–8 week mesocycles instead of repeating the same week indefinitely; alternates Base/Build when no event date is set. |
| **6. Individuality** | Onboarding v2 profile + 6-week actual history + athlete-specific norms | Every block and 2-week plan respects the athlete's riding days, per-day time caps, strength days, injuries, ERG setup, and personal recovery response (never age). |
| **7. Reversibility** | Away dates + `trends` break detection + `recovery_and_breaks` | Busy spells keep 2 sessions/wk with some intensity (holds endurance up to 15 weeks, `[Published]`: Spiering 2021); breaks > 14 days step back a progression level (`[JP choice]`) and suggest a test after long illness (`[Published]`: Zheng 2022). |
| **8. Diminishing Returns** | Deterministic caps (`≤ 2` Above-threshold sessions/wk) + periodized stimulus shifts | Prevents stacking excess high-intensity work (`[Published]`: Stöggl & Sperlich 2015) and rotates block focus + deloads when adaptation flattens. |

---

## 4. Home & Progress phase display hook (zero-token follow-up)

Once `coach_roadmaps` is stored, two lightweight read-only display additions become trivial (no AI calls):
- **Home:** A single status line under the plan/week summary, e.g. *"Build 1 · Week 2 of 4 · 10 weeks to Mallorca 312"*.
- **Progress:** A compact **Current training phase** card showing the active phase, week in block, phase focus, and upcoming phase transitions (e.g. Base → Build → Specificity → Taper) alongside the existing goal cards.

*(Scoped as a small UI follow-up slice after the Roadmap backend is live, so it doesn't bloat the coaching slices.)*

---

## 5. Updated vertical-slice build sequence

1. **Slice 2 — Modular coaching knowledge loader + clean split (`v2.5.1`):** Build `cyclotron/coach/_knowledge.py` + `cyclotron/coach/knowledge/` splitting existing `house.md`/`methods.md` with CI tests (no new coaching rules yet).
2. **Slice 3 — Curated Session Library (`cyclotron/workouts/_archetypes.py`):** Implement the 15 parametric archetypes (L1–L4, ERG/non-ERG variants, time-cap fitting) and allow `plan` cards to reference `{archetype, level, minutes}`.
3. **Slice 4 — Training Block Roadmap + `planning_core` + `gran_fondo`:** Add `coach_roadmaps` storage + roadmap card acceptance, write verified `planning_core` and `gran_fondo` modules using the Roadmap + Session Library, and verify with a real "Plan ahead" call on JP's data (ask JP first, ~$0.30).
4. **Slice 4b — Home & Progress phase display:** Show active phase / week-in-block / countdown on Home and Progress (zero tokens).
5. **Slice 5+ — Remaining discipline modules:** Add `race`, `brevet`, and `multi_day` one discrete slice at a time.

---

## 6. Additional primary cycling sources verified (18 Dec 2026)

*(All other sources — Coggan, Friel, Stöggl & Sperlich 2015, Oliveira 2024, Almquist 2022, Bosquet 2007, Wang 2023, Hunter & Maunder 2025, Spragg 2024, Spiering 2021, Zheng 2022, Karsten 2015 — are already verified in `docs/d2/sports-science-reference.md`.)*

- **Seiler, S., Jøranson, K., Olesen, B. L., & Hetlelid, K. J. (2013).** *Adaptations to aerobic interval training: interactive effects of exercise intensity and total work duration.* Scand J Med Sci Sports, 23(1), 74–83. PubMed: https://pubmed.ncbi.nlm.nih.gov/21812820/ (35 trained recreational cyclists, 2 HIIT sessions/wk × 7 weeks; 4×8 min at ~90% HRpeak outperformed 4×4 min and 4×16 min on VO2peak, power at VO2peak, and power at 4 mmol/L lactate.)
- **Rønnestad, B. R., Hansen, J., Nygaard, H., & Lundby, C. (2020).** *Superior performance improvements in elite cyclists following short-interval vs effort-matched long-interval training.* Scand J Med Sci Sports, 30(5), 849–857. PubMed: https://pubmed.ncbi.nlm.nih.gov/31977120/ (18 elite male cyclists, 3 weeks; 3×13×30s/15s short intervals produced greater gains in 20-min power and Wmax than effort-matched 4×5 min intervals.)
