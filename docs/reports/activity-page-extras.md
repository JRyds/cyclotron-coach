# Report: Activity page extras (branch `claude/project-thread-754ybx`, draft PR into `claude/project-thread-rtr81y`)

Date: 15 Dec 2026. Built by Claude from `docs/gemini/task-activity-page-extras.md` (the seven items JP agreed). Not merged.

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
- Re-running stored rides: `sync/_work.py:26` calls `analysis.catch_up()` on each sync, which reworks every bundle whose `processing_version` is below the constant. So the version bump alone re-runs stored rides on the next sync. The release version number (2.0.5) is not bumped; that is JP's release decision.
- Z2 temperature: `z2_blocks` does not store it (as PR #3 said) but the matching `steady_blocks` entry does; it is read from there.

## Differences from the task or draft (for JP)
1. The task says the only change outside `web` is (g). (d) also adds one line to `dataprofile/api.py` to export the existing decoder, because web may not use a private module. Alternative: copy the decoder into web.
2. Heart rate switch is `bpm | Zones`. The draft also lists `% max`; the seven items do not, so it is not built.
3. Sets weight: kg when recorded, else a dash. v1 read "Bodyweight" for 0 kg on exercises in its Connect catalogue file; that file is not in v2 and was not in the task.
4. Calendar back link goes to that ride's month (`/calendar?view=month&date=<ride day>`).
5. Route colour follows power Zones first, else heart rate Zones; plain cyan otherwise (draft).
6. Not changed: Chart figures text table stays in watts; the Efforts and Power curve tables are not switched.

## Checks
`ruff format`, `ruff check`, `lint-imports` (6 kept), `pytest` all pass (see PR). New tests: `web/tests/test_activity_extras.py` (every item, including no weight, no L/R, no power on a climb, no FTP/max HR) and `analysis/tests/test_climb_load.py`. Clicked through at 1280 px and 390 px on a made-up 2 hour outdoor ride, a hilly ride, a strength session and an indoor ride, with and without a weight: no console errors (map tiles are blocked in this sandbox).

## Not checked
Real rides on JP's server; how the zone colours look on real data; the dark map tiles (blocked here); a real strength activity with Garmin's own exercise names; re-run of stored rides on the server.
