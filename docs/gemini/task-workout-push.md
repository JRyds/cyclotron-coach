# Task: how CycloTron can put planned workouts on JP's Garmin Edge (research only)

Read `docs/gemini/rules.md` first and follow it. **Research only: change no code.**

## Why
Release 2.3 (`dispatch` module, see `docs/d3/technical-design.md` section 10) must send planned workouts to Garmin
so they appear on JP's Edge, and move or remove them when the plan changes. Choose the route before building it.

## Findings so far (Claude, 11 Dec, check each again)
1. The official Garmin Training API (Garmin Connect Developer Program) is for businesses only; a home app for two
   people is unlikely to be accepted. Check the current terms and whether any personal route exists.
2. intervals.icu can push planned workouts to Garmin Connect up to 7 days ahead. **Unknown:** whether CycloTron can
   create those workouts on intervals.icu through intervals.icu's own API, and what that costs or needs.
3. python-garminconnect (unofficial) broke in March 2026 when Garmin changed sign-in, and has had frequent releases
   since. **Unknown:** how stable it has been since, and whether workout upload and scheduling work today.

## What to do
1. Check findings 1 to 3 against their sources (official docs, the libraries' GitHub repos and issue trackers,
   release notes). Note the date of each source.
2. Look for any other route (for example a FIT workout file copied to the Edge over USB, or another service that
   syncs to Garmin). Say for each whether it covers send, move and remove.
3. For each route: how it works, what JP must set up, what can break and how often it has, cost, and how much of
   2.3's design (`dispatch` reads `calendar` session versions and queues send, move and remove jobs) it fits.
4. Recommend one route, with a fallback, in plain words.

## Output
Write `docs/reviews/workout-push-research.md` (route table first, then the recommendation, then sources). Commit
with the message "Workout push research" and push to `claude/project-thread-rtr81y` (docs only, no code). Reply to
JP in a few lines: the recommendation, anything he must decide, and the report path.
