# Review: PR #36 plan workout wording (v2.3.2), 17 Dec 2026

Reviewer: Claude (Opus). Verdict: **sound, merged** into claude/project-thread-rtr81y as 1a0976a (squash of d0b2fd2).

## Checks run by Claude
- ruff check: all passed; ruff format --check: 326 files formatted; lint-imports: 6 kept, 0 broken; pytest -q: 429 passed.
- CI on the PR head: `checks` and `rules` both green.
- Only change to coach text: the added `<workout>` block in house.md (pure addition; methods.md and D2 untouched; D2 does not mirror house.md, so correctly left alone).

## Wording against the real checks (all match, nothing invented)
- Step types, duration kinds, duration fields: `_check_steps.py` Step and `duration_column`.
- Limits: time 1-86399, distance 1-42949672, kcal 1-4294967295, HR 50-100, power 30-300, count 2-99, name 1-80, notes 512: `_limits.py`.
- power_pct_ftp range 30-300, low not above high; target may be omitted (open); rest step has no target: `_check_targets.py`, Step validator.
- Intent list = activities.LABELS (4 intents + 6 tests). Extra fields refused (extra="forbid").
- Repeat steps are plain Step (not the tagged union), so items inside a repeat do not strictly need `item`; the wording asking for it is harmless.
- Worked example is real JSON, validates with ERG on and off (work steps 4 min), and stores a plan card through the fake client (tests in test_plan_workout_wording.py).

## Error message
- `union_tag_not_found` / `union_tag_invalid` at workouts.<key>.items.<n> now gives a plain sentence; it reaches the retry text and the final CoachError (fits the 300-character cut for the first error). Other errors keep their text (tested).

## Things to fix later (not blockers)
1. **3-minute rule missing from the wording.** For an athlete with ERG off, calendar.preview refuses any Bike step with a power target under 3 minutes. The coach sees `ride_settings.erg` but is never told the rule, so short intervals (for example 5 x 1 min) would be refused once; the retry message names the rule, so the second try should pass, at the cost of an extra call. One sentence in house.md would prevent it.
2. **Plain message slightly overstated.** It says a step "needs ... a duration and a target"; in fact the target is optional, a rest step must have none, and lap_press has no duration. Suggest: "A step also needs type, duration_kind and its length field; a repeat needs count and steps."
3. **Token estimate is low.** +236 words is right, but the block is mostly JSON (2,089 characters), which tokenises at about 3-3.5 characters per token: roughly 600-700 tokens per call, not ~330. Still small (cached system prompt). TRACKER/HANDOFF/report say ~330.

## Not checked
- A real Plan ahead call on JP's server producing a plan card. This is still outstanding (Claude and JP check together after the new image runs).
