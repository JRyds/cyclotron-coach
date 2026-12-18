# Modular Coaching Architecture (Approved Blueprint, 17 Dec 2026)

Design blueprint for replacing the single-file `house.md` + `methods.md` prompt dump in `cyclotron/coach/_package.py` with discrete, trigger-loaded coaching modules. Supersedes the unapproved drafts in `docs/handover/coach-knowledge/` and `docs/handover/coach-knowledge-split-17-dec.md`.

## 1. Problem being solved
Today (`v2.4.1`), `_package.system(kind)` loads the entire `house.md` (~1,131 words) and `methods.md` (~3,791 words) on every call regardless of call type or rider goal. That sends irrelevant instructions on every call and has no discipline-specific cycling methodology.

## 2. Three-layer module architecture
Coaching knowledge lives as small, single-purpose files under `cyclotron/coach/knowledge/` (~250–400 words per module) assembled deterministically by code before each call:

### Layer 1 — Always loaded (cached across every call)
- **`core`**: coach identity, serious/friendly tone, plain English, "use only figures sent", and hard "Never" rules (no Garmin estimates, no age, no diagnosis, no source citations to the athlete).

### Layer 2 — Loaded by call kind (at most one per call)
- **`ride_note`**: loaded on `check`, `note`, and activity `reply` (how to read timeline sections, efforts, W′ balance, efficiency factor, decoupling, durability, and app tables).
- **`planning_core`**: loaded on `plan` calls, and on `chat` / `note` calls when `input_level == "suggestions"` and planning is active. Holds cycling training principles (progressive overload, specificity, recovery/deload, individual response, maintenance, figure-goal targeting, and event taper).
- **`flag_wording`**: loaded only on `flag` calls (Milestone 5).

### Layer 3 — Loaded by athlete profile and live data triggers
- **Discipline module (at most one loaded, only when Main Goal is an event):**
  - `gran_fondo` (**first discipline built**, Slice 4): long climbs, steady pacing, late-ride durability, long-ride fuelling, 2-week taper.
  - `race`: repeated surges above threshold, VO2 max / anaerobic repeatability, recovery between hard efforts, 2-week taper.
  - `brevet`: long-distance endurance pacing well below threshold, multi-hour durability and fuelling; high-intensity bursts are low priority.
  - `multi_day`: back-to-back riding days, managing consecutive-day fatigue, conservative daily pacing, 2-week taper.
  - When Main Goal is **A figure** (`FTP`, `Best 5-minute power`, `Best 20-minute power`, `Watts at the middle of Power Z2`) or **Maintenance**, **no event discipline module loads** — `planning_core` handles figure targeting (ending in a retest, no race taper) or maintenance riding (steady fitness hold, no peak or taper).
- **Context add-ons (loaded only when triggered by profile, data, or conversation):**
  - `recovery_and_breaks`: a morning marker is on, a break/illness ended within 14 days, or the athlete mentions fatigue/illness.
  - `tests_and_thresholds`: `plan.ftp_check.on` is true, a test suggestion is due, or the athlete asks about FTP, CP, max HR, or zones.
  - `strength_and_other_sports`: the athlete's profile lists strength or other regular sessions, or the athlete asks about them.

Within a multi-turn thread, loaded modules stay monotonic (once triggered in a thread, kept for the rest of that thread) so prompt caching holds across turns.

## 3. Hard rules in code vs coaching judgment in modules
- **Enforced in deterministic code and CI** (`cyclotron/coach/_plan_checks.py`, `_checks.py`, and module tests):
  - Plan window (≤ 2 weeks), riding days only, per-day time cap, no sessions on away dates, weekly minutes cap, ≤ 2 Above-threshold sessions per week, ≥ 3-minute non-ERG step rule, no hard ride the day after a leg-tiring session, `ftp_check` guard, voice/banned-word/no-source-citation checks, and figure-citation checks.
- **In coaching modules:** coaching judgment and cycling methodology only.
- **Sourcing rule (non-negotiable):**
  - Every cycling principle or threshold in a module is backed by a verified primary cycling source recorded in `docs/d2/` (never sent to the AI).
  - Never use running studies or unverified paper summaries as cycling rules.
  - Never invent numbers to fill gaps; any house rule without a published cycling figure is explicitly marked `[JP choice]` and requires JP's explicit "yes".

## 4. Goal switching behaviour
When an athlete changes their Main Goal (e.g., `Race` → `Brevet`, or `Brevet` → `Maintenance`) in Settings:
1. **Instant module swap:** Layer 3 selects the discipline module from the current Main Goal on the very next call; old discipline rules are no longer loaded.
2. **Clean conversation cutoff:** Saving the profile moves the profile-start timestamp (`docs/drafts/onboarding.md` §6), automatically marking old open plan cards as superseded and stopping pre-change notes and chats from being sent to the coach.
3. **Training history preserved:** Rides, fitness, FTP, and health stay untouched; the coach builds the new plan from the athlete's actual last 6 weeks of riding.

## 5. Onboarding input contract (`docs/drafts/onboarding.md`)
Every Onboarding field maps directly to a code rule or module trigger:
- **Step 1 (`/setup`):** FTP & max HR + how known (`ftp_method`, `max_hr_method`) → `ftp_check` / `tests_and_thresholds`.
- **Step 2 (Your week):** riding days, minutes per day, trainer, ERG → code-enforced daily time caps and ≥ 3-minute non-ERG step rule.
- **Step 3 (Other regular sessions):** activity, frequency, days, duration, `legs` → `strength_and_other_sports` trigger + code-enforced recovery spacing.
- **Step 4 (Days away):** date ranges → code-enforced blank days + `recovery_and_breaks`.
- **Step 5 (Goals — locked 17 Dec):**
  - **An event:** `Gran fondo`, `Race`, `Brevet`, `Multi-day` (distance `1–10,000 km`, climbing `0–20,000 m`, required `Number of days` `2–30` for `Multi-day`, date required) → triggers the matching Layer 3 discipline module and 2-week taper.
  - **A figure:** `FTP`, `Best 5-minute power`, `Best 20-minute power`, `Watts at the middle of Power Z2` (`30–600 W`, date required) → `planning_core` measure targeting (no event module).
  - **Maintenance:** tick box → `planning_core` maintenance mode (hold current fitness, no peak or taper).
  - Dropped: `Weight`, `Something else`, `Time trial`, `Other`.
- **Step 6 (Injuries):** current injuries + what to avoid → sent in `athlete` profile, respected by `core`.
- **Step 7 (Coaching preferences):** `input_level` (`Reviews only` / `Questions` / `Suggestions`), `detail`, `encouragement`, `intensity_mix`, `notes` (500 chars) → controls coach activity level, note length, praise, and intensity-mix checks (independent of Step 5 goals).

## 6. Vertical-slice build sequence
*(Updated 18 Dec 2026 alongside `docs/d2/training-blocks-and-library.md`.)*
1. **Slice 1 — Onboarding redo (`v2.4.2`–`v2.5.0`, merged):** Built the 8-step Onboarding, Settings > What the coach knows, real Start again, and old-notes cutoff against this locked contract.
2. **Slice 2 — Modular knowledge loader + clean split (`v2.5.1`):** Replace `_package.system()` with the 3-layer loader (`cyclotron/coach/knowledge/`), split existing `house.md`/`methods.md` cleanly with CI tests proving only triggered modules load and no rule is silently dropped.
3. **Slice 3 — Curated Session & Progression Library:** Build the ~15 parametric cycling archetypes (Levels 1–4, ERG and non-ERG ≥ 3 min variants, auto-scaled to day time caps) so `plan` cards pick proven sessions instead of writing raw `<workout>` JSON from scratch.
4. **Slice 4 — Training Block Roadmap + `planning_core` + `gran_fondo`:** Add stored multi-week Training Block Roadmaps (`Base → Build → Specificity → Taper`) feeding the 2-week Calendar window, write `planning_core` and `gran_fondo` from verified primary cycling sources, and verify with a real "Plan ahead" call on JP's data (ask JP first, ~$0.30).
5. **Slice 4b — Home & Progress phase display:** Show current phase / week-in-block / countdown on Home and Progress (zero tokens).
6. **Slice 5+ — Remaining discipline modules:** Add `race`, `brevet`, and `multi_day` one discrete slice at a time.
