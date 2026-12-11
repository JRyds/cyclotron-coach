# Task 2: 2.3 spike, write a workout FIT and test it through Intervals.icu

Read `docs/gemini/rules.md` and `docs/HANDOFF.md` first. Branch `gemini/2.3-write-workout`; not merged by you.

## Why
Decision 1 in `docs/HANDOFF.md`: Intervals.icu is the 2.3 route only if a planned workout arrives on JP's Garmin
with the exact targets CycloTron sets: absolute watts and absolute bpm (annex C.17.1 in `docs/d2/v1-rules-carried.md`).

## Part A: `fit.write_workout()` (code, held for review)
1. Port v1's `app/workout_fit.py` (sibling `CycloTron` repo, `origin/main`) into the `fit` module as a private file,
   exposed as `write_workout()` in `cyclotron/fit/api.py`. Keep v1's behaviour, including skip-last-recover
   unrolled into plain steps. Input is plain data (steps with duration and absolute watt or bpm targets), output
   is FIT bytes. `garmin_fit_sdk` stays inside `fit`.
2. Port v1's tests for it; add one that decodes the written file with `fit.read()`-style decoding and checks every
   target.

## Part B: live test with JP (report, no code merged)
1. A throwaway script in `tools/` (not committed if it holds anything personal) builds one 20-minute test workout:
   warm-up, 3 x 3 minutes at absolute watts, one step at absolute bpm, cool-down.
2. With JP present and his Intervals.icu API key in an environment variable, upload it twice for a date in the next
   7 days: (a) as the FIT file (`file_contents_base64`), (b) as Intervals.icu workout text with watts. Send a
   browser-like User-Agent. Then delete both through the API by `external_id`.
3. JP checks Garmin Connect and his Edge: do the steps, watts and bpm match exactly? Did delete remove them?
4. Write `docs/reviews/2.3-intervals-test.md`: what was sent, what arrived (JP's words or screenshots described),
   pass or fail per target type, and the Edge model and firmware. Push to the live branch (docs only).
Never commit the API key.
