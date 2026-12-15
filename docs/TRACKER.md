# Tracker

Every draft, report and branch with its state: agreed / built / waiting / dropped. Kept current after every handover,
merge and release (project rule 11). CI fails a pull request that changes code without changing this file.

Started 15 Dec 2026 from `docs/HANDOFF.md` (sections 2 and 5) and the merged PR #2. Claude: check each line against
GitHub before relying on it; it is a first cut.

| Item | Where | State |
|---|---|---|
| Release 2.0.5 (display fixes, indoor NP, sourced guides) | PR #2 merged into `claude/project-thread-rtr81y` | built, merged |
| Milestone 1 diary calendar | `docs/drafts/m1-diary-screens.md`, `docs/reports/m1-diary.md` | built, merged with 2.0.5 |
| Milestone 2 planned sessions | `docs/drafts/m2-planned-sessions.md`, branch `gemini/m2-planned-sessions` | agreed, not started |
| Milestone 3 coach writes the month | `docs/drafts/m3-coach-month.md` | waiting for JP's corrections |
| Progress page | `docs/drafts/progress-page.md` | waiting for JP |
| One-stop activity page | `docs/drafts/one-stop-activity-page.md` | waiting for JP |
| Milestone 4 push via Intervals.icu | `docs/gemini/task-workout-push.md` | waiting (JP tests Edge targets first) |
| Milestone 5 flags, FTP/test cards, weekly summary | HANDOFF section 2 | agreed, not started |
| Activity page PR #3 | GitHub PR #3 | paused, awaiting JP |
| PR rules check in CI | this PR | built, waiting for JP's merge |
