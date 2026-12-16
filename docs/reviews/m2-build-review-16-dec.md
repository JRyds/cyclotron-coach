# Review: Milestone 2 build, branch gemini/m2-planned-sessions at 7a26b82 (Claude, Opus, 16 Dec 2026)

Read-only. Nothing edited, committed or pushed. Base: claude/project-thread-rtr81y (merge base 218bb4e). v1: JRyds/cyclotron main at 1237691.

## Verdict
Sound to merge after two process steps (open a PR so CI runs; update docs/TRACKER.md in it). One medium code problem (Unmatch does not stick), fine to fix in the next build.

## Files read
docs/HANDOFF.md, docs/TRACKER.md, docs/gemini/rules.md, docs/reports/m2-planned-sessions.md, docs/drafts/m2-planned-sessions.md (sections 1-14), docs/reviews/m2-planned-sessions-review-16-dec.md, .github/workflows/ci.yml and pr-rules.yml, .github/pull_request_template.md, tools/pr_check.py; code: cyclotron/calendar/* (migration, _matching, _sessions, _figures, _check_steps, _limits, api), coach/_store.py + api.py diff, sync/_work.py diff, web/_calendar_sessions.py, web/_calendar_plan.py, web/_calendar.py, tests/test_annex_constants.py diff; v1 app/plan.py 110-260, app/workouts.py 30-81 and 294-325.

## Checks run (real output)
On 7a26b82: ruff check "All checks passed!"; ruff format --check "269 files already formatted"; lint-imports "Contracts: 6 kept, 0 broken."; pytest -q "344 passed".
On a local merge of 7a26b82 into rtr81y (clean, no conflicts): same results, 344 passed.
Largest files: web/_workout_form.py 295, science/_ride_parts.py 298; largest api.py: sync 145, calendar 82.

## Draft sections 8-14
1. Eight tables, all STRICT with athlete_id NOT NULL: calendar/migrations/0001_calendar.sql. Built.
2. "Placed by" on each session: calendar_sessions.source (athlete/coach). Built.
3. Plan-change log: calendar_changes, written by schedule/move/remove/version-adopt (_sessions.py). Built.
4. Versioned edits, today-and-later unmatched sessions move: _sessions.py:129-180 = v1 plan.py adopt_version. Built.
5. Non-ERG 3-minute rule: _check_steps.py:156-178, identical to v1 workouts.py:294-316; ERG from athletes settings key "erg". Built.
6. Automatic matching: _matching.py:18-64, same rules and order as v1 plan.py match_rides. Built.
7. Hand matching today and past: _matching.py:67-96; web offers it when day <= today. Built.
8. Decision 1 planned time from timed steps only: _figures.py:29-42, web/_calendar_plan.py:160-164. Built.
9. Decision 2 intent copied only without a coach note: _matching.py:9-15 + new coach.noted_activities (coach/_store.py, tested). Built for web calls; see problem 2 for sync.
10. Decision 3 Unmatch leaves intent: _matching.py:99-107. Built; see problem 1.
11. Decision 4 Garmin calendar items dropped: none in calendar templates or web/_calendar*.py. Built.
12. Annex constants: calendar added to BUILT; tags listed as a difference; other constants equal v1. Test passes.

## Problems
1. Medium. Unmatch does not stick. The next automatic match (any new synced ride, or any Schedule or Move on the Calendar) matches the same ride to the same session again if the ride's file carries the plan's workout name. Proven with a throwaway test (match, unmatch, match returns 1 again). Sources: _matching.py:18-64 keeps no record of an unmatch; web/_calendar_sessions.py:76,154; sync/_work.py:51. Rare until Milestone 4, because rides seldom carry the plan's name before then. Fix: remember hand unmatches and skip that ride/session pair in automatic matching.
2. Low. sync calls calendar.match(athlete_id) without the coach-note set. The report says a newly synced ride has no note, but match() looks at every unmatched named ride on a planned day, not only new ones. With problem 1, an older noted ride with no label could get the plan's intent and mark its coach note out of date. Fixing problem 1 removes most of this; limiting sync's match to the newly stored rides removes the rest.
3. Process. No pull request exists, so CI has never run on this branch (ci.yml runs only on pull requests and main). The PR checklist cannot be green yet.
4. Process. docs/TRACKER.md is not updated: M2 still "agreed; not built", queue 4a/4b "waiting for JP's yes", no row for gemini/m2-planned-sessions. tools/pr_check.py would fail a PR ("Code changed but docs/TRACKER.md did not").
5. Note. Version stays 2.0.5 in pyproject.toml; rules.md item 18 says bump for a release. Static files are content-hashed since PR #6, so no stale-script risk.

## Not checked
Gemini's laptop/phone click-through (ran on Gemini's machine; JP signed off the UI himself). Real rides with a workout name. D3 and traceability.md edits (done in PR #11, not re-read).

## Next build (report section 5 item 4)
Optional Weight (kg) on /setup, saved as an onboarding weight value, superseded by Garmin weigh-ins. setup.html:9 currently says weight is not asked.
