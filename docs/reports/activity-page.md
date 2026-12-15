# Report: Activity page (draft PR #3, branch `claude/project-thread-qro3b7`)

Date: 15 Dec 2026. Built by Claude from `docs/drafts/one-stop-activity-page.md` (Gemini, agreed with JP 12 Dec). Display only, no database changes. Not merged.

## What it shows
Header figures, route map, chart, and the Stats, Zones, Power curve, Efforts and Laps tabs. Coach notes stay at the top. Everything is read from the stored bundle, FIT parts and streams. Map: Leaflet (v1's copy) on free dark tiles, no key. Chart: self-drawn SVG, like the Home charts.

## Checks run
`ruff format`, `ruff check`, `lint-imports` (6 kept), `pytest` (269 passed). Clicked through on a made-up 2 hour hilly ride at 1280 px and 390 px: no console errors apart from map tiles blocked by the sandbox. Figures on the page were compared with the stored session values.

## Where it differs from the draft (decisions)
1. Stops use 3 minutes, as the coach and Home count them (science STOP_MIN_S), not the draft's 2; pedalling counts as moving.
2. Efforts show "Work before (kJ)" in place of kJ/kg, which needs a weight the bundle may not hold.
3. Steady Z2 blocks have no temperature column: `z2_blocks` does not store it.
4. Climbs show no power, % FTP or HR columns: the bundle does not store them.

## Not built (listed for JP)
W/kg switch; zone-coloured chart lines and route; Strength Sets tab; L/R balance; "back to Calendar" link when opened from the Calendar.

## Not checked
Real rides on JP's server; the dark map tiles loading (sandbox blocks the tile host); a ride with a coach note; a structured workout ride (Execution score block is untested on real data).
