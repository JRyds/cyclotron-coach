# Tracker: drafts, reports and branches (17 Dec 2026)

One place to check project state. States: **agreed** (JP said yes, not built), **built** (merged into `claude/project-thread-rtr81y`), **waiting** (drafted, not started), **unapproved** (rejected/untrusted draft), **dropped**. Updated by Gemini with every PR.

## Active work and queue (agreed 17 Dec, Option B)

| Order | Item | State | Note |
|---|---|---|---|
| 1 | Handover cleanup (`gemini/handover-cleanup`) | in progress (docs PR) | Updates `docs/HANDOFF.md` and `docs/TRACKER.md` for Gemini workflow (`gh` for PR/CI and merging on JP's go-ahead), live `v2.4.1` state, and Option B sequence |
| 2 | Modular coaching architecture (design only) | agreed next | Design from first principles: discrete trigger-loaded modules, input contract, verified cycling sources only. `docs/handover/coach-knowledge/*` and `docs/handover/coach-knowledge-split-17-dec.md` treated as untrusted reference notes |
| 3 | Onboarding redo build (`docs/drafts/onboarding.md`) | waiting on item 2 | Layout approved in PR #43 (`gemini/onboarding-mockup`, kept open); adjust fields to match coaching module inputs before building |
| 4 | Coaching modules build (vertical slices) | waiting on item 2 | Build slice by slice (core + planning principles + first discipline), verified with a real Plan ahead call (ask JP first, ~$0.30) |
| 5 | Later items | waiting | 4 x 8 min VO2 session; strength sessions as Calendar notes; VO2 rep watts vs FTP; empty "Plan ahead" threads in Conversations; M4 (Intervals.icu push); M5 (Flags, FTP/test suggestions, weekly summary) |

## Drafts (`docs/drafts/` and `docs/handover/`)

| File | State | Note |
|---|---|---|
| `docs/drafts/m1-diary-screens.md` | built | Calendar as a diary; live from v2.0.5 (PR #2) |
| `docs/drafts/one-stop-activity-page.md` | built | Activity page (PR #3) and 7 extras (PR #5) |
| `docs/drafts/progress-page.md` | built | Progress page, 15 kJ/kg durability step, goal histories; merged in PR #19 (v2.2.0) |
| `docs/drafts/m2-planned-sessions.md` | built | Planned sessions and Workout Builder; merged in PR #12, version bumped to v2.1.0 in PR #14, fixes in PR #16 (v2.1.1) |
| `docs/drafts/m3-coach-month.md` | built | 6 slices merged in PR #27, #28, #29, #31, #33, #34 (v2.2.2–v2.3.1), plus plan fixes in PR #36 (v2.3.2), PR #38 (v2.4.0), PR #41 (v2.4.1); real Plan ahead verification still required after plan changes |
| `docs/drafts/onboarding.md` | agreed layout (PR #43 open) | 8-step onboarding, Start again, 500-char notes, up to 3 goals, event-type updates (1–10,000 km, tour days, no time trial). Held until coaching module inputs are confirmed |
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
| `real-ride-check.md`, `figure-guides-check.md`, `m2-m3-drafts.md`, `progress-and-activity-mockups.md`, `drafts-review-15-dec.md` | Audits, mock-ups and design references (climb flat-end trimming in `real-ride-check.md` remains waiting, unchecked against Garmin) | Reference |

## Active branches

| Branch | State |
|---|---|
| `claude/project-thread-rtr81y` | **Live branch** (`:preview` image, v2.4.1, latest merge PR #44) |
| `gemini/onboarding-mockup` | Open PR #43 (docs/mock-up only); approved layout, held open until coaching module inputs are confirmed |
| `gemini/handover-cleanup` | Docs-only PR updating `docs/HANDOFF.md` and `docs/TRACKER.md` |

Older `claude/*` and `gemini/*` branches from PRs #2–#44 (other than open PR #43) are merged or superseded (including PR #40 `claude/project-thread-3p94in`, closed).
