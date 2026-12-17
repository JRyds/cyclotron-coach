# Review: M2 fixes, PR #16, branch gemini/m2-fixes at be55c50 (Claude, Opus, 16 Dec 2026)

Read-only. Nothing edited, committed or pushed in the repo. Base: claude/project-thread-rtr81y at c014d3a (unchanged since the branch was made). v1: JRyds/cyclotron main.

## Verdict
The code is sound and all three items work as the task file asks. One visible line is now wrong (problem 1). Fix that line or accept it, mark the PR ready for review, then it can merge.

## Files read
docs/HANDOFF.md, docs/TRACKER.md, docs/gemini/rules.md, docs/gemini/task-m2-fixes.md, docs/reports/m2-fixes.md, project file reviews/m2-build-review-16-dec.md, PR #16 body; code diff of every changed file; calendar/_matching.py (whole), calendar/migrations/0001_calendar.sql 113-150, sync/_work.py 30-60, web/_setup.py, athletes/_profile.py 10-40, athletes/_values.py 38-60, web/_history.py 21-30 and 60-70, web/_history_guides.py 27-28, trends/_history.py 70-77, trends/_markers.py 20-100; v1 app/routes/settings.py 200-256, app/migrations/0002_new_data_model.py 104-110.

## Checks run (real output, on be55c50)
- ruff check: "All checks passed!"
- ruff format --check: "274 files already formatted"
- lint-imports: "Contracts: 6 kept, 0 broken."
- pytest -q: "354 passed, 1 warning in 44.01s"
- GitHub: checks = success, rules = success; mergeable, state clean; PR is a draft.
- Extra throwaway test (not committed): setup with Weight 72,5, then /history/weight shows 72.5 and still says "Never typed in here"; Home shows 72.5.

## Item by item
1. Unmatch sticks: done. unmatch() records the ride in calendar_unmatched (_matching.py:115-132); match() skips those rides (:32-34, :44, :51); match_by_hand() clears the memory (:107-110). Keyed on (athlete_id, activity_id), migration 0002_unmatched.sql, so Move and version changes do not lose it. Applies to Schedule, Move and sync because all call match(). Tests: test_matching.py (unmatch then match, Move away and back, hand match then second Unmatch, other ride still matches), test_calendar_plan.py web test.
2. Sync only new rides: done. sync/_work.py:37-53 collects stored ids and calls match(only=...). No new imports; contracts kept. Coach-note skip from sync (rule 3) not built: sync cannot reach coach without breaking a contract; new rides have no note yet, so nothing is left unsafe. Web calls still pass noted. Tests: test_sync.py (old vs new ride, nothing stored = no match), test_matching.py (only= limits, non-candidate ids).
3. Weight on /setup: done. Field after Birth date, before FTP (setup.html:17), intro line changed (setup.html:9), saved as onboarding value (_setup.py:36-52), WEIGHT_KG = (30, 200) (_profile.py:15). Same-day weigh-in wins (test_pages.py). No backfill before setup day, unchanged.
4. Version 2.1.1 in pyproject.toml and platform/api.py; largest changed file test_calendar_plan.py 289 lines (limit 300).

## Problems
1. Low-medium, visible. Weight history page still says "Your weigh-ins from Garmin. Never typed in here." (web/_history.py:67, and the guide web/_history_guides.py:28) but now lists the weight typed at setup. Gemini listed it for JP instead of changing it. Suggested wording: "Your Garmin weigh-ins, and any weight you entered at setup."
2. Low, docs. The report cites v1 settings.py:209-214 for the 30-200 kg limit; those lines are the spin-up setting. The real v1 sources are settings.py:249-256 and 0002_new_data_model.py:109. The numbers are right.
3. Low. v1 rounded a typed weight to 0.1 kg (settings.py:250); v2 stores what is typed (72,55 stays 72.55). Harmless.
4. Note. trends/_history.py:75 uses only Garmin weigh-ins for the weight trend marker. That is right (a typed value is not a measurement) and should stay.
5. Process. PR is a draft; it must be marked ready for review before GitHub will merge it.

## Not checked
JP's confirmation of 30-200 kg (said to be in the Antigravity chat; not visible here). Gemini's browser click-through. Real rides with a workout name and a real Garmin weigh-in.
