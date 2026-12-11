# Milestone 1: calendar as a diary

Read `docs/gemini/rules.md` and `docs/HANDOFF.md` first.

## What it is (JP, 11 Dec)
A calendar that records each day like a diary: rides, other activities and health (resting HR, HRV, sleep,
weight), going back through all stored history. Tap a ride to open its activity page. Stored data only, no AI.

## Part A: screens draft (doc only)
1. Read v1's final calendar (sibling `CycloTron` repo, `origin/main`): `app/routes/calendar.py`,
   `app/templates/calendar.html`, `_cal_pop.html`, `calendar_pop.html`, `calendar_note.html`, `app/static/calendar.js`,
   and the calendar part of `app/static/style.css`.
2. Write `docs/drafts/m1-diary-screens.md`: a short plain numbered list per screen (month view, week or day view if
   v1 has one, the day pop-up): what each shows, where its data comes from in v2 (module and `api.py` function), and
   what differs from v1 and why (v1 also showed planned workouts; those come in milestone 2). Mark anything
   unknown. No mock-ups. Commit, push to the live branch.

## Part B: build on `gemini/m1-diary` (held for Claude's review)
1. Port v1's calendar markup, `calendar.js` and styles; add a Calendar entry to the menu. Days show stored
   activities (sport icon, name, time, NP for rides) and the day's health figures; tapping a ride opens
   `/activities/<id>`; tapping a day opens v1's pop-up. Move back through months to the first stored day.
2. Read data only through `activities`, `health`, `trends` and `analysis` `api.py` functions. If one is missing, add
   the smallest read function to that module's `api.py` in its own commit and say so in the report.
3. Tests for the page and each new function. Checks from HANDOFF section 3.5.
4. **Test copy on JP's laptop:** run the branch locally with its own data folder
   (`CYCLOTRON_DATA_DIR=<new folder> uvicorn cyclotron.web.api:create_app --factory --port 8750`). For real data,
   ask JP either to copy the latest nightly backup from the server's `/data/backups/` into that folder, or to sign up
   in the test copy with his Garmin key so it fetches his 90 days. Never write to the server. Click through phone
   and laptop sizes (rule 16), then give JP the link (http://localhost:8750/).
5. Report: `docs/reports/m1-diary.md` (HANDOFF section 3.4).
