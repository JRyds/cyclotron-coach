# Tracker: every draft, report and branch (15 Dec 2026)

One place to check. States: **agreed** (JP said yes, not built), **built** (in the live branch), **waiting** (drafted, JP has not picked it up), **dropped**. Updated by Claude whenever something changes.

## Drafts (docs/drafts/)

| File | State | Note |
|---|---|---|
| m1-diary-screens.md | built | Calendar as a diary; live in 2.0.5 |
| one-stop-activity-page.md | agreed; partly built in draft PR #3, not live | Called the Activity page. Review 15 Dec: sound. 7 unbuilt items (W/kg, zone colours, Sets, L/R, Calendar link, kJ/kg, climb power/HR) + Z2 temperature recommended yes; waiting for JP |
| progress-page.md | waiting | Review 15 Dec: fix 4 points (see reports/drafts-review-15-dec.md) then JP's yes; build after M2 |
| m2-planned-sessions.md | waiting | Review 15 Dec: sound, 2 small fixes; needs JP's yes before Gemini builds 4a/4b |
| m3-coach-month.md | waiting | Review 15 Dec: fix (coach package scope, unchecked outside numbers); build after M2 is live |

## Reports (docs/reports/)

| File | What it is | State |
|---|---|---|
| display-fixes.md | Gemini's 2.0.5 display tidy-up | built (merged in PR #2) |
| m1-diary.md | Gemini's diary calendar build | built (merged in PR #2) |
| figure-guides-check.md | 11 unsourced claims and 9 mismatches in the figure guides | fixes applied in 2.0.5 |
| real-ride-check.md | v2 figures checked against v1 on real rides | indoor NP bug fixed in 2.0.5; Gemini's climb flat-end trimming (ClimbPro recall 12/12) is waiting, unchecked against Garmin |
| m2-m3-drafts.md | Source of the M2, M3, Progress and Activity page drafts | reference |
| progress-and-activity-mockups.md | Mockup report for Progress and Activity page | reference |
| drafts-review-15-dec.md | Claude's review of the 4 weekend drafts | waiting for JP |
| activity-page.md | Claude's build report for the Activity page (checks, what differs from the draft) | waiting for JP |

## Queue in docs/HANDOFF.md (section 5)

| Item | State |
|---|---|
| 4a. Milestone 2 part 1 (calendar module and Workout Builder) | waiting |
| 4b. Milestone 2 part 2 (planned-session screens) | waiting |

## Branches

| Branch | State |
|---|---|
| claude/project-thread-33yhrg | docs only: this tracker + drafts review, not merged |
| claude/project-thread-fj5yvg | PR rules check in CI (has its own first-cut TRACKER.md), waiting for JP's merge |
| claude/project-thread-qro3b7 | Activity page, draft PR #3 into rtr81y, not merged |
| claude/project-thread-rtr81y | live branch (:preview), has 2.0.5 + diary (PR #2 merged) |
| claude/project-thread-qf24xv | same commit as rtr81y (release thread) |
| gemini/display-fixes | built, merged into rtr81y |
| gemini/m1-diary | built, merged into rtr81y |
| claude/project-thread-h5ssol | old design docs (D3 review), not live |
| claude/project-thread-jkmdvi | old (10 Dec), not live |
| claude/project-thread-s9esd3 | old D2 docs, not live |
