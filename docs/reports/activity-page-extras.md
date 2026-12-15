# Report: Activity page extras (branch `claude/project-thread-754ybx`, draft PR into `claude/project-thread-rtr81y`)

Date: 15 Dec 2026. Built by Claude (Gemini had no credit left) from `docs/gemini/task-activity-page-extras.md` (the seven items JP agreed), plus four follow-ups JP agreed on 15 Dec (below).

## Files read (handover)
`docs/HANDOFF.md` (roles, branches, queue), `docs/TRACKER.md` (states of every draft/report/branch), the job file above (the seven items and rules), `docs/reports/drafts-review-15-dec.md` (Claude's check of each item against v1 and stored data), `docs/reports/activity-page.md` (what PR #3 built and left out), `docs/drafts/one-stop-activity-page.md` (the agreed draft), `docs/gemini/rules.md`; code: `web/_activity.py`, `_ride_chart.py`, `_ride_tables.py`, `templates/activity.html`, `_ride_view.html`, `static/ride.js`; v1: `app/templates/activity_page.html`, `app/static/activity.js`, `app/sport_display.py`, `app/activity_format.py`, `app/activity_data.py`.

## The seven items (one commit each; (a) and (b) are separate commits)
| Item | Done | Where |
|---|---|---|
| (a) W/kg switch | yes | `web/_ride_units.py`, `_ride_tables.py` (headline NP, Stats power figures, Laps Avg Power), `_ride_view.html` switch, `ride.js` (chart pop-out). Weight = bundle `weight_used_kg` (the weight in force on the ride day). No weight: button stays, off, with "No weight from Garmin" |
| (b) Zones colour | yes | `_ride_chart.py` (zone limits from `values_used` FTP and max HR), `ride.js` (line segments, route, legend) |
| (c) Sets tab | yes | `web/_ride_sets.py`, `_ride_view.html` |
| (d) L/R balance | yes | `_ride_tables.stats`; decoder re-exported as `dataprofile.api.lr_balance` |
| (e) Calendar link | yes | `?from=calendar` on Calendar links, `_activity.py` |
| (f) kJ/kg, Z2 temperature | yes, both confirmed stored | `kj_before` / weight; `steady_blocks.temperature_c` joined to the Z2 block by start second |
| (g) Climb power, % FTP, HR | yes | `analysis/_efforts.climb_load`, `PROCESSING_VERSION` 5 to 6 |

## What I found where the task said unknown
- Re-running stored rides: `refresh_after` in `sync/_work.py:25` calls `analysis.catch_up()`, which reworks every bundle whose `processing_version` is below the constant. It runs only after a sync that brings new activities (line 50) or new health readings (line 79), and when FTP, max HR or set HR is changed (`sync/api.py:108`), not on every sync. So the version bump re-runs stored rides at the next such sync. The release version number (2.0.5) is not bumped; that is JP's release decision.
- Z2 temperature: `z2_blocks` does not store it (as PR #3 said) but the matching `steady_blocks` entry does; it is read from there.

## Four follow-ups (JP said "do it", 15 Dec), one commit each
1. **Bodyweight** in the Sets tab: v1's rule and v1's reference file (`web/connect_bodyweight_exercises.json`, 379 entries from Garmin Connect's exercise catalogue, read by v1 on 2 Dec 2026, copied unchanged; not re-read from Connect for v2). No load on a listed exercise reads Bodyweight, else a dash. The Exercises table reads Bodyweight only when every set of that exercise is bodyweight.
2. **Heart rate `% max`** switch (bpm | % max | Zones): Avg HR and Max HR in Stats, the Laps Avg HR column, the headline Avg HR on other sports and the chart pop-out, using the max HR in force on the ride day. Not offered without a max HR.
3. **Calendar back link after a save**: saves, coaching, answers, replies and hide redirect with `?from=calendar` when the form's page (the Referer) had it.
4. **Units remembered** in the browser under v1's key `cyclotron.rideChart`: power W, W/kg, Zones and heart rate bpm, % max, Zones. v1 also remembered which chart lines were shown, smoothing and the distance axis; those are not remembered here (not asked).

## Differences from the task or draft (for JP)
1. The task says the only change outside `web` is (g). (d) also adds one line to `dataprofile/api.py` to export the existing decoder, because web may not use a private module. Alternative: copy the decoder into web.
2. (Settled by follow-up 2.) The heart rate switch now has `% max`.
3. (Settled by follow-up 1.) Sets show Bodyweight as v1 did.
4. Calendar back link goes to that ride's month (`/calendar?view=month&date=<ride day>`).
5. Route colour follows power Zones first, else heart rate Zones; plain cyan otherwise (draft).
6. Not changed: Chart figures text table stays in watts; the Efforts and Power curve tables are not switched.

## Checks
`ruff format`, `ruff check`, `lint-imports` (6 kept), `pytest` (311) all pass. New tests: `web/tests/test_activity_extras.py` (every item, including no weight, no L/R, no power on a climb, no FTP/max HR) and `analysis/tests/test_climb_load.py`. Clicked through at 1280 px and 390 px on a made-up 2 hour outdoor ride, a hilly ride, a strength session and an indoor ride, with and without a weight; after the follow-ups: save keeps the Calendar link, units carry to the next ride, Bodyweight shows. No console errors (map tiles are blocked in this sandbox).

## Not checked
Real rides on JP's server; how the zone colours look on real data; the dark map tiles (blocked here); a real strength activity with Garmin's own exercise names; re-run of stored rides on the server.
