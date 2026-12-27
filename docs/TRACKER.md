# Tracker: drafts, reports and branches (27 Dec 2026)

One place to check project state. States: **agreed** (JP said yes, not built), **built** (merged into `claude/project-thread-rtr81y`), **waiting** (drafted, not started), **unapproved** (rejected/untrusted draft), **dropped**. Updated by Gemini with every PR.

## Active work and queue (agreed 17 Dec, Option B)

| Order | Item | State | Note |
|---|---|---|---|
| 1 | Handover cleanup (`gemini/handover-cleanup`) | built (PR #45) | Updated `docs/HANDOFF.md` and `docs/TRACKER.md` for Gemini workflow (`gh` for PR/CI and merging on JP's go-ahead), live `v2.4.1` state, and Option B sequence |
| 2 | Modular coaching architecture (design only) | agreed (PR #43) | Approved 3-layer modular design in `docs/d2/coaching-architecture.md` (4 disciplines: `Gran fondo`, `Race`, `Brevet`, `Multi-day`; `Gran fondo` first; `Maintenance` mode; `Weight`/`Something else`/`Time trial`/`Other` dropped) |
| 3 | Onboarding redo — Slice 1a (backend, v2.4.2) | built (PR #47) | Structured v2 profile schema, safe v1→v2 migration, compact coach package (≤ 1,200 tokens), `profile_start` old-notes cutoff, and `coach.start_again` backend |
| 3b | Onboarding redo — Slice 1b (screens, v2.5.0) | built (PR #48) | 8-step Onboarding UI, Settings > What the coach knows, Start again screen, old-chat banner, and built-in browser click-through |
| 3c | Training Block Roadmap & Session Library (design only) | built (PR #49) | Two-tier multi-week Roadmap + 15 parametric cycling archetypes (L1–L4) + 8 training principles + Home/Progress phase display (`docs/d2/training-blocks-and-library.md`) |
| 4 | Coaching modules — Slice 2 (loader + clean split, v2.5.1) | built (PR #50) | 3-layer loader (`cyclotron/coach/_knowledge.py`) + clean split into `cyclotron/coach/knowledge/` with monotonic thread caching and CI tests |
| 4b | Coaching modules — Slice 3 (Session Library, v2.5.2) | built (PR #51) | 15 parametric cycling session archetypes (L1–L4, ERG/non-ERG ≥ 3 min) wired into `plan.archetypes` and `_plan_checks.py` |
| 4c | Coaching modules — Slice 4 (Roadmap + `gran_fondo`, v2.6.0) | built (PR #52) | `coach_roadmaps` table + `roadmap` card + `plan.roadmap` + `gran_fondo.md` discipline module + upgraded `planning_core.md` |
| 4d | Coaching modules — Slice 4b (Home & Progress phase display, v2.6.1) | built (PR #53) | Active training phase line on Home + Current training phase card on Progress, zero AI tokens |
| 4e | Plan archetype pipeline fix (v2.6.2) | built (PR #54) | Unified `parse_plan()` expansion/validation across `_plan_checks.py`, `_checks.py`, and `_flow.py` + end-to-end tests |
| 4f | Plan & Roadmap UX polish (v2.6.3) | built (PR #55) | Accept plan redirects to Calendar, roadmap breakdown + Accept & plan next 2 weeks, starter buttons, Power Z2 wording |
| 4g | Visual roadmap grid + Fri–Sun planning window (v2.6.4) | built (PR #56) | CT-styled month-by-week roadmap grid with floating pop-out tooltip on Coach & Progress + Fri–Sun two-full-upcoming-weeks window |
| 4h | Coaching modules Slice 5 + ongoing constraints + question reply buttons (v2.7.0) | built (PR #57) | Added `race`, `brevet`, `multi_day` discipline modules; `coach_profile` ongoing-constraint preservation; button-choice planning question replies |
| 4i | Sports-science % Max HR zones (v2.7.1) | built (PR #58) | Replaced Garmin 50-90% HR defaults with Seiler/Olympiatoppen `55/72/82/87/92%` cutoffs and cycling names, bumped `PROCESSING_VERSION` to 8, updated D2 §3 and tests |
| 4j | Auto catch-up on `PROCESSING_VERSION` upgrades (v2.7.2) | in progress (PR) | Run `catch_up` on startup `tick()` and 0-new-ride Refresh with Event Log entry; preserves historical per-day FTP/max HR (`gemini/auto-catch-up-processing`) |
| 5 | Later items | waiting | Strength sessions as Calendar notes; VO2 rep watts vs FTP; empty "Plan ahead" threads in Conversations; M4 (direct Garmin Connect workout push via `python-garminconnect`, not Intervals.icu); M5 (Flags, FTP/test suggestions, weekly summary) |

## Drafts (`docs/drafts/` and `docs/handover/`)

| File | State | Note |
|---|---|---|
| `docs/drafts/m1-diary-screens.md` | built | Calendar as a diary; live from v2.0.5 (PR #2) |
| `docs/drafts/one-stop-activity-page.md` | built | Activity page (PR #3) and 7 extras (PR #5) |
| `docs/drafts/progress-page.md` | built | Progress page, 15 kJ/kg durability step, goal histories; merged in PR #19 (v2.2.0) |
| `docs/drafts/m2-planned-sessions.md` | built | Planned sessions and Workout Builder; merged in PR #12, version bumped to v2.1.0 in PR #14, fixes in PR #16 (v2.1.1) |
| `docs/drafts/m3-coach-month.md` | built | 6 slices merged in PR #27, #28, #29, #31, #33, #34 (v2.2.2–v2.3.1), plus plan fixes in PR #36 (v2.3.2), PR #38 (v2.4.0), PR #41 (v2.4.1); real Plan ahead verification still required after plan changes |
| `docs/drafts/onboarding.md` | agreed (PR #43) | 8-step onboarding, Start again, 500-char notes, up to 3 goals, locked Step 5 (`Gran fondo`, `Race`, `Brevet`, `Multi-day`; power figures only; `Maintenance`; 1–10,000 km; Multi-day days). Aligned with `docs/d2/coaching-architecture.md` |
| `docs/d2/coaching-architecture.md` | agreed (PR #46) | Approved 3-layer modular coaching blueprint (Core, Call-kind, Discipline + Context add-ons), Onboarding input contract, goal-switching behaviour, and vertical-slice plan |
| `docs/d2/training-blocks-and-library.md` | agreed (PR #49) | Two-tier planning design (multi-week Training Block Roadmap + 2-week Calendar), 15 parametric cycling archetypes (L1–L4, ERG/non-ERG), 8 training principles mapping, Home/Progress phase display hook |
| `docs/handover/switch-plan.md` | agreed with changes | Switch from Claude to Gemini; agreed 17 Dec with fresh-context Gemini review, `gh` installed for PR/CI reporting and merging on JP's go-ahead in chat, Option B order, and no separate task files for small fixes |
| `docs/handover/coach-knowledge/*` and `docs/handover/coach-knowledge-split-17-dec.md` | unapproved | Four superseded/unapproved Claude drafts (`coaching-modules-spec.md`, `events.md`, `planning-rules.md`, `coach-knowledge-split-17-dec.md`). Do not build from these; audit in `docs/handover/reviews/modules-spec-audit-17-dec.md` |

## Merged build reports (`docs/reports/`)

| File | Summary | Merged |
|---|---|---|
| `display-fixes.md`, `m1-diary.md` | v2.0.5 display fixes and Milestone 1 diary calendar | PR #2 |
| `activity-page.md`, `activity-page-extras.md` | Activity page (PR #3) and 7 extras (PR #5) | PR #3, #5 |
| `m2-planned-sessions.md` | Milestone 2 planned sessions and Workout Builder (v2.1.0 bumped in PR #14) | PR #12 |
| `m2-fixes.md` | Unmatch sticks, sync matches new rides only, setup weight (v2.1.1) | PR #16 |
| `progress-page.md` | Progress page, 15 kJ/kg durability step, goal histories (v2.2.0) | PR #19 |
| `coach-wording.md` | 7 approved coaching rules in `methods.md` and D2 (v2.2.1) | PR #23 |
| `m3-slice1.md` to `m3-slice6.md` | Milestone 3 slices 1–6 (v2.2.2–v2.3.1) | PR #27, #28, #29, #31, #33, #34 |
| `plan-workout-wording.md` | `<workout>` format in `house.md` and plain item-tag message (v2.3.2) | PR #36 |
| `plan-fixes.md` | 30 fixes from the first real Plan ahead call (v2.4.0) | PR #38 |
| `plan-ask-first.md` | Ask-first planning questions vs plan card, non-ERG distance/calorie refusal (v2.4.1) | PR #41 |
| `onboarding-backend.md` | Slice 1a: v2 structured profile schema, migration, compact package, old-notes cutoff, Start again (v2.4.2) | PR #47 |
| `onboarding-screens.md` | Slice 1b: 8-step Onboarding wizard, Settings > What the coach knows, Start again screen, old-chat banner (v2.5.0) | PR #48 |
| `coaching-loader.md` | Slice 2: 3-layer modular coaching knowledge loader + clean split (v2.5.1) | PR #50 |
| `session-library.md` | Slice 3: 15 curated parametric cycling session archetypes (L1–L4, ERG/non-ERG) (v2.5.2) | PR #51 |
| `roadmap-and-gran-fondo.md` | Slice 4: Training Block Roadmap (`coach_roadmaps`), `gran_fondo` discipline module, upgraded `planning_core` (v2.6.0) | PR #52 |
| `phase-display.md` | Slice 4b: Active training phase status line on Home and phase card on Progress (v2.6.1) | PR #53 |
| `plan-archetype-pipeline.md` | Unified `parse_plan()` expansion/validation path for curated archetype plan cards (v2.6.2) | PR #54 |
| `plan-ux-polish.md` | Plan & Roadmap UX polish: Calendar redirect, roadmap breakdown, Accept & plan next 2 weeks, starter buttons, Power Z2 wording (v2.6.3) | PR #55 |
| `roadmap-grid-and-window.md` | CT-styled month-by-week roadmap grid with floating pop-out tooltip on Coach & Progress + Fri–Sun two-week planning window (v2.6.4) | PR #56 |
| `slice5-and-chat-ux.md` | Slice 5 discipline modules (`race`, `brevet`, `multi_day`), ongoing-constraint `coach_profile` updates, and button-choice question replies (v2.7.0) | PR #57 |
| `hr-zones-seiler.md` | Replaced Garmin 50-90% HR defaults with Olympiatoppen / Seiler (2010) `55/72/82/87/92%` cutoffs and cycling names, bumped `PROCESSING_VERSION` to 8 (v2.7.1) | PR #58 |
| `auto-catch-up-processing.md` | Run `analysis.catch_up()` on startup `tick()` and 0-new-ride Refresh with Event Log entry (v2.7.2) | in PR (`gemini/auto-catch-up-processing`) |
| `real-ride-check.md`, `figure-guides-check.md`, `m2-m3-drafts.md`, `progress-and-activity-mockups.md`, `drafts-review-15-dec.md` | Audits, mock-ups and design references (climb flat-end trimming in `real-ride-check.md` remains waiting, unchecked against Garmin) | Reference |

## Active branches

| Branch | State |
|---|---|
| `claude/project-thread-rtr81y` | **Live branch** (`:preview` image, v2.7.1, latest merge PR #58) |
| `gemini/auto-catch-up-processing` | Auto catch-up on `PROCESSING_VERSION` upgrades (v2.7.2), PR into `claude/project-thread-rtr81y` |

Older `claude/*` and `gemini/*` branches from PRs #2–#46 are merged or superseded (including PR #40 and PR #43, closed).
