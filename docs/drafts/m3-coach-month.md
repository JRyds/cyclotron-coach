# Milestone 3: The coach writes the month — draft for JP and Claude to correct

Draft by Gemini, 12 Dec 2026 (`docs/gemini/task-m2-m3-drafts.md`, docs only — nothing built).
Markers: **(Y)** what JP asked or agreed on 11–12 Dec; **(P)** Gemini proposal; **unknown** for gaps left open for Claude and JP to decide.
Checked against: `docs/d2/sports-science-reference.md` (D2), `docs/d2/coaching-methods.md`, `docs/d2/v1-rules-carried.md`, `docs/d3/technical-design.md` (D3), `docs/d4/screens.md` (D4), `cyclotron/coach/_schema.py`, `cyclotron/coach/_chat.py`, `cyclotron/coach/house.md`, and `.importlinter`.

---

## 1. Writing a 4-week month

1. **(Y)** **How the athlete starts it (zero tokens without a button, D4):** a **Plan month** button on Calendar opens a dedicated `plan` thread in Coach chat. Nothing is generated automatically in the background.
2. **(Y)** **What a "month" spans:** **4 full Monday–Sunday weeks** (plus the remaining days of the current week if started mid-week), matching D2's Monday–Sunday load, intensity mix, and 2–3 build + 1 easier week rhythm (D2 §11, §16).
3. **(Y)** **Short planning questions first:** before drafting the 4-week plan, the coach may ask **0–3 brief questions** whose answers would change the month (upcoming travel, busy weeks, indoor vs outdoor preference, priority focus), or go straight to the draft when nothing is needed.
4. **(P)** **What the coach is sent in the planning package (D2 §12, D3 §7.2):**
   - Athlete values in force (FTP, max HR, weight, CP, W′ with dates and methods), coach settings, and coach profile (goals, training days & long day, indoor/ERG setup, injuries/niggles, training preferences, other activities).
   - Athlete data profile (`dataprofile.as_of(today)`): power records (8 durations), coverage, typical rides, aerobic trend (EF, decoupling, durability, watts at set HR), capacity, load, recovery norms.
   - Last 6 weeks of daily fitness, fatigue, form, and TRIMP; last 14 mornings against usual; intensity mix over 7 days, 4 weeks, and 6 weeks; recent breaks; open flags/suggestions (once Milestone 5 lands).
   - Current calendar state from `calendar.api`: recent planned vs done (including missed sessions), existing upcoming planned sessions (each tagged `source: athlete | coach`), Calendar Notes, and Dated Goals.
5. **(Y)** **One whole-month Accept/Decline card:**
   - The coach explains the 4-week plan in plain words (phase, weekly focus, why each choice fits the athlete — autonomy-supportive per D2 §11) and attaches **one whole-month Accept/Decline card**.
   - The card displays:
     - A **week-by-week preview** (phase, weekly focus, planned hours and session count, each day's session with expandable steps showing % targets converted to today's watts and bpm).
     - A plain **list of changes** before accepting: **Added**, **Moved or changed**, and **Removed**.
   - Nothing changes on the calendar until the athlete presses **Accept**; every card and decision is stored (`coach_actions`, D4).
6. **(Y)** **Tweaking before and after accepting:**
   - Before pressing Accept, the athlete can reply in chat (*"move Thursday's intervals to Wednesday"*, *"week 3 is busy, drop to 4 hours"*) and the coach returns a revised Accept/Decline card.
   - After accepting, the athlete can still move, edit, or remove any single day directly on Calendar (Milestone 2).
7. **(Y)** **Coach-written workout rules:**
   - Short, plain, dateless names (e.g. `Endurance 90 min`, `Threshold 3×12 min`, `Easy spin 45 min`), 1–80 chars, so workouts remain reusable and readable when moved or pushed to the Edge in Milestone 4.
   - Every proposed workout must satisfy Milestone 2's validation rules before the card is shown (targets as % of FTP or max HR only, non-ERG timed active steps ≥ 3 min, valid step/repeat limits — annex C.17.1–2, E.24).
   - Every proposed workout carries a v2 intent (`Easy`, `Steady`, `Hard`, or one of the 6 D2 §10 tests).
8. **(Y)** **Protecting past, matched, and athlete-placed sessions:**
   - Past sessions (`local_date < today`) and matched sessions are **never** altered or removed.
   - Accepting a new month replaces only unmatched future `coach`-placed sessions; any `athlete`-placed session stays untouched unless explicitly listed in the card's **Moved or changed** or **Removed** section.
   - Accepting records a new calendar version (`calendar_versions` / `replaces_id`) so Milestone 4 (`dispatch`) sees every change.
9. **(Y)** **Ongoing Improvement (when there is no dated event goal):**
   - Run repeating 4-week **Base ↔ Build** cycles guided by D2's own aerobic decoupling rule (D2 §6, §11): stay in **Base** 4-week blocks while decoupling on long steady rides is ≥ 5%; move to a 4-week **Build** block once decoupling stays under 5%; return to Base (or a steady **Maintenance** month during busy spells per Spiering 2021, D2 §18) without a fake race taper. *(Flagged as a D2 gap in Section 4 below for Claude to formalize in D2.)*

---

## 2. Editing the plan after rides and in chat

10. **(Y)** **Post-ride plan edits inside existing "Get coaching" (zero extra API calls):**
    - Enabled when the athlete's coach input level is `suggestions` (D2 §12, annex C.16.1).
    - Because the activity package already includes the current plan and upcoming sessions (D2 §12 item 11, D3 §7.2), the coach attaches a compact **plan-edit Accept/Decline card** directly beneath the activity note **only when the ride or recent mornings warrant changing the upcoming schedule**. If the ride went roughly to plan, no card is attached.
    - The card shows the same plain **list of changes** (**Added**, **Moved or changed**, **Removed**) with a one-sentence reason.
11. **(Y)** **Scope of post-ride edits:** limited to the **next 7–14 days** (remainder of the current week and next week) so a single ride never silently rewrites weeks 3–4.
12. **(Y)** **Ad-hoc plan edits in Coach chat:** the athlete can ask in Coach chat anytime (*"I'm coming down with a cold"*, *"missed Tuesday's ride"*, *"work trip next week"*) and receive a plan-edit Accept/Decline card.
13. **(Y)** **Respecting athlete-placed sessions:** each planned session in the coach package carries `source` (`athlete` or `coach`), so the coach respects sessions the athlete added or moved by hand and explains why whenever it proposes moving one.
14. **(Y)** **Missed sessions and chronic non-adherence (JP preference 12 Dec; D2 gap flagged in Section 4):**
    - **One-off missed hard session (1–3 days):** never cram a missed hard session into a rest day or back-to-back with another hard session. Drop it and resume the schedule as written (or shift by 1 day *only* if recovery spacing before the next hard session remains intact).
    - **Longer interruption (4–7 days or 1–2+ weeks):** ease back in with 1–2 easy/aerobic days (especially after illness); after 1–2+ weeks off, step back to an easier Base rebuild week rather than jumping straight into Build intervals (D2 §11, Zheng 2022).
    - **Repeated weekly misses:** do not silently accept chronic non-adherence. The coach calls out the pattern explicitly, asks what is getting in the way (wrong days, too much volume, hidden fatigue), and proposes a realistic redesigned block via an Accept/Decline card.

---

## 3. What D2 already says about building a month (quoted with sections)

Checked against `docs/d2/sports-science-reference.md` and `docs/d2/coaching-methods.md` on 12 Dec 2026:

1. **Season phases and moving from Base to Build:**
   - `docs/d2/sports-science-reference.md` §11 (Planning): *"Season phases: Transition 1-6 weeks, preparation 3-4, base 8-12, build 6-8, peak 1-2, race 1-3, counted back from the goal"* (Friel / Rowe annual plan guide).
   - `docs/d2/sports-science-reference.md` §11 & §6: *"Moving from base to build: Decoupling under 5% on long steady rides"* (Friel).
   - `docs/d2/sports-science-reference.md` §11: *"Block or traditional periodisation: Either: equal results when load is matched"* (Almquist 2022).
2. **Recovery / easier weeks:**
   - `docs/d2/sports-science-reference.md` §11: *"Easier weeks: Two or three weeks of build, then an easier week; chosen by how the athlete recovers, never by age"* (Annual plan guide).
   - `docs/d2/coaching-methods.md` ("Planning"): *"Two or three build weeks, then an easier week, chosen by how this athlete recovers, never by age."*
3. **Load progression and single-ride recovery:**
   - `docs/d2/sports-science-reference.md` §11: *"Load increase: Gradual, judged by week-on-week change in the athlete's own load and response. Friel's 5-8 CTL points a week are on the TSS scale, so not used on TRIMP"* (Friel; Impellizzeri 2020).
   - `docs/d2/sports-science-reference.md` §4: *"The published form and ramp-rate bands are on the TSS scale, so it never quotes them for TRIMP. No load ratio predicts injury (Impellizzeri 2020), so it never warns on one."*
   - `docs/d2/sports-science-reference.md` §2: *"Coggan's guide: under 150 usually recovered next day; 150-300 gone by the second day; 300-450 some fatigue after two days; over 450 several days."*
4. **Intensity mix:**
   - `docs/d2/sports-science-reference.md` §11: *"Mostly low intensity (over 70% in most studies), some threshold, some high; pyramidal for recreational riders, polarised also valid"* (Stöggl & Sperlich 2015; Rosenblat 2025; Oliveira 2024).
   - `docs/d2/sports-science-reference.md` §16: target bands for the athlete's chosen mix (Power Z1–2 / Z3–4 / Z5+, or HR zones without power): **pyramidal** (`65–85% / 12–28% / 3–10%`), **polarised** (`72–85% / 0–10% / 10–20%`), **threshold** (`40–60% / 35–55% / 0–12%`).
5. **Taper, breaks, and busy spells:**
   - `docs/d2/sports-science-reference.md` §11: *"Taper: About 2 weeks, volume cut 41-60%, intensity and frequency kept"* (Bosquet 2007; Wang 2023: 8–14 days best).
   - `docs/d2/sports-science-reference.md` §11 & §10: *"After a break: Rebuild from the lower level; some riding during a break limits the loss"* (Zheng 2022: ~4% VO2 max drop within a month off, ~9% beyond).
   - `docs/d2/sports-science-reference.md` §18: *"Endurance holds up to 15 weeks on 2 sessions a week, or with volume cut by a third to two thirds, if intensity is kept"* (Spiering 2021).
6. **Tests:**
   - `docs/d2/sports-science-reference.md` §10: six test protocols (20-minute default = 95%, 5-minute, 8-minute = 90% of higher, Ramp = 75% of best 1 min, Critical power 3/7/12 min with 30 min between, Progression) and four reactive triggers (IF > 1.05 over ~60 min; best 20 min × 95% ≥ 3% above FTP; maximal efforts or CP from rides well above FTP; after a long break or illness).
   - `docs/d2/sports-science-reference.md` §15: FTP retest flag fires on 2 of 3 signs over 3 weeks vs the 6 before (watts at set HR down ≥ 3% for 21 days; RPE up ≥ 1 across 3+ comparable rides; power steps ≥ 90% FTP under 70% in-range on 2 workouts).
7. **Session-to-session progression and coaching style:**
   - `docs/d2/sports-science-reference.md` §11: *"Next session from the last: Not found as a published rule. The coach proposes a progression (more time in the zone, or more repeats), explains why, and the athlete decides."*
   - `docs/d2/sports-science-reference.md` §11: *"How the coach coaches: autonomy-supportive. It gives the reason for each piece of advice, offers choices, and acknowledges the athlete's view"* (Mossman 2022).

---

## 4. What D2 does NOT cover — `unknown` gaps for Claude and JP to decide

Every gap below is **unknown** in D2 today. Listed with the sources a cycling coach would normally use (checked 12 Dec 2026) and any initial preference JP gave on 12 Dec:

1. **Unknown — Recovery-week reduction % and intensity touch:**
   - *D2 gap:* D2 §11 says *"Two or three weeks of build, then an easier week"* with no guidance on how much to reduce volume/load or whether to keep brief intensity.
   - *Normal coaching source:* Joe Friel (*The Cyclist's Training Bible* / TrainingPeaks Rest & Recovery weeks, checked 12 Dec 2026): typically **40–50% reduction in volume/load** over **3–5 days** of significantly reduced load, keeping short easy spins (frequency kept, duration cut) and stripping most intensity (optional short sharp touch in Build/Peak).
   - *For Claude & JP:* decide whether D2 should state Friel's ~40–50% volume drop as a guide (with easy spinning) or leave recovery-week sizing to coach judgement against the athlete's fatigue/mornings.
2. **Unknown — Hard sessions per week and recovery spacing (including other sports):**
   - *D2 gap:* D2 specifies intensity *time* bands (§16) but not how many hard days per week, minimum recovery spacing between high-intensity days, or how to place cycling intervals around the athlete's `other_activities` (running, hiking, strength) and `availability` (training days + long day).
   - *Normal coaching source:* Stephen Seiler (2010, *Int J Sports Physiol Perform*, *"What is Best Practice for Training Intensity and Duration Distribution in Endurance Athletes?"*, checked 12 Dec 2026): ~80% low-intensity sessions / ~20% high-intensity sessions, typically **2 hard sessions per week** for most endurance athletes (1–3 depending on total frequency); Friel (*Cyclist's Training Bible*): avoid back-to-back high-intensity days (generally ≥ 48 h recovery between hard sessions) and place long rides away from peak fatigue.
   - *For Claude & JP:* confirm whether D2 should name "~2 hard sessions/week, separated by easy/rest days, coordinated with other sports" as a planning guideline.
3. **Unknown — Structuring a month with no dated event goal ("Ongoing Improvement"):**
   - *D2 gap:* D2 §11 builds phases backwards from a dated goal; it does not specify what to do when the athlete has general fitness or undated metric goals.
   - *Normal coaching / app sources (checked 12 Dec 2026):* TrainerRoad Plan Builder (loops **Base → Build → Base → Build** cycles rather than holding Build indefinitely; *Maintaining Fitness* flattens load); Garmin Cycling Coach (rolling load/recovery daily workouts); Xert (continuous improvement rate).
   - *JP preference (12 Dec):* **Base ↔ Build 4-week cycling** driven by D2 §6/§11's own < 5% decoupling rule, plus a steady Maintenance month during busy periods (Spiering 2021). Needs Claude to formalize in D2 §11.
4. **Unknown — Proactive fitness-test cadence inside a planned block:**
   - *D2 gap:* D2 §10 and §15 define reactive triggers for suggesting a test, not whether the coach should schedule tests proactively on a fixed cadence.
   - *Normal coaching source:* Friel / TrainingPeaks often place a test at the end of a recovery week or at phase transitions (roughly every 6–8 weeks), whereas reactive coaching tests only when signs warrant it.
   - *JP preference (12 Dec):* **Reactive only** (D2 §10/§15 signals or when the athlete asks) — no fixed calendar test timer. Needs Claude to confirm in D2 §11.
5. **Unknown — Week-on-week load / hours progression ceiling on TRIMP:**
   - *D2 gap:* D2 §11 explicitly excludes Friel's 5–8 CTL/wk (TSS scale) on TRIMP and D2 §4 cites Impellizzeri (2020) that no load ratio predicts injury, leaving weekly ramp magnitude open.
   - *Normal coaching source:* Friel (*TrainingPeaks* ramp rate, TSS-only); general coaching heuristic of ~5–10% weekly duration increase as a conservative guideline (not a validated injury cut-off).
   - *Proposal for Claude & JP:* do **not** invent a rigid TRIMP ramp number (which would contradict D2 §4/§11); let the coach judge gradual increases from the athlete's own 6-week TRIMP history, weekly hours, and morning readings.
6. **Unknown — Post-ride plan-edit triggers and missed-session rules:**
   - *D2 gap:* D2 has no explicit rules on what constitutes a trigger to propose a mid-week edit, nor how to handle missed key sessions or chronic non-adherence.
   - *Normal coaching source:* Joe Friel (*The Cyclist's Training Bible* / TrainingPeaks, checked 12 Dec 2026) and CTS coaching guidance: never cram missed workouts (1–3 days missed → resume as planned; 4–7 days / illness → easy aerobic re-entry; 1–2+ weeks → step back to Base); ~90% consistency drives steady improvement, while dropping near ~70% signals the plan does not fit real life and must be redesigned collaboratively.
   - *JP preference (12 Dec):* Never cram missed hard work into rest days or back-to-back hard days; call out repeated weekly misses explicitly and propose a realistic redesign. Needs Claude to formalize in D2 §11 and `coaching-methods.md`.
7. **Unknown — Workout interval design and session-to-session progression:**
   - *D2 gap:* D2 §11 explicitly marks next-session progression **Not found** as a published rule and does not prescribe interval durations, work:rest ratios, or block progressions per zone.
   - *Normal coaching source:* Seiler et al. (2013, *Scand J Med Sci Sports* 23(1):74–83, checked 12 Dec 2026: 4×8 min at ~103–110% FTP / ~90% HRmax with 2 min easy outperformed 4×4 and 4×16 in trained recreational cyclists); Coggan/Allen/Friel progressive time-in-zone principles (extending work duration or adding repeats before raising intensity).
   - *Proposal for Claude & JP:* keep D2 §11's stance — do not hard-code rigid workout templates; let the coach choose sensible progressions (e.g. more time in zone or another repeat) and explain the reason on the card.

---

## 5. Technical unknowns for Claude (D3 / `coach` + `calendar` integration)

1. **Unknown — Action card schema for multi-session plans:** `cyclotron/coach/_schema.py` currently allows `ACTION_KINDS = ("coach_profile", "test", "intensity_mix", "break")` and a single `action: Action | None` (`house.md`: *"One at a time"*). Adding a `plan` action kind whose `content` carries structured sessions + new/reused workouts (with full step validation in `cyclotron/coach/_checks.py` against Milestone 2's annex C.17.1–2 & E.24 rules before saving the card) keeps the one-card-per-reply pattern intact. Claude to confirm the exact JSON shape.
2. **Unknown — Thread kind and API effort level:** D3 §2 lists `coach_threads.kind` as `activity/general/onboarding/weekly/flag/break` (needs `'plan'` added), and D3 §7.3 does not yet set the effort level for `plan` calls (proposal: `high`, matching `note` and `weekly`).
3. **Unknown — Workout reuse vs creating fresh library workouts:** when the coach writes a month containing repeated workouts (e.g. `Endurance 90 min` twice a week), should it reuse an identical existing library workout (same steps/targets/intent) or create one workout entry per distinct workout in the month? Proposal: reuse identical coach workouts within the library to avoid cluttering `/workouts`.
4. **Unknown — Relationship between `calendar_goals` (D3 §2) and `athletes_coach_profiles` (`goals`):** Milestone 2 reads dated goals directly from `athletes.coach_profile()`. Confirm whether `calendar_goals` is only needed if Milestone 3 stores per-goal season phase dates (Base/Build/Peak/Race windows) separately from the coach profile.
