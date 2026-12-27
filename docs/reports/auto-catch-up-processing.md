# Report: Automatic `PROCESSING_VERSION` catch-up (`v2.7.2`)

Date: 27 Dec 2026
Branch: `gemini/auto-catch-up-processing` (from `claude/project-thread-rtr81y` at `ef3e690`)

## Problem
`analysis.catch_up()` was only called inside `sync/_work.py::refresh_after()`, which only ran when Garmin returned at least one new activity or new health day. Upgrading the container to v2.7.1 (`PROCESSING_VERSION = 8`) or pressing Refresh with 0 new rides left stored rides on `processing_version = 7`, causing the Activity Zones tab to pair v2.7.1 names (`Recovery`–`VO2 Max`) with old `50–90%` bpm ranges.

## What was done
1. **`cyclotron/sync/_work.py`**: added `catch_up_if_needed(athlete_id)` which runs `analysis.catch_up(athlete_id)` and refreshes `trends` and `dataprofile` when any rides were reprocessed; called it in `activities_pass()` even when 0 new rides arrive.
2. **`cyclotron/sync/api.py`**: ran `_work.catch_up_if_needed(a)` under `_guarded` at the top of `tick()` (before `garmin.has_key`), so container startup upgrades stored bundles even without a Garmin fetch. Keeps each ride's historical per-day FTP, max HR, weight, CP, and locked resting HR.
3. **`cyclotron/analysis/api.py`**: logged a `"processing"` Event Log entry (`Reprocessed N activities to processing version V`, or `N of M`) whenever `catch_up()` reprocesses rides; no log entry when already up to date.
4. **Tests**: extended `test_catch_up_redoes_only_older_versions` (Event Log check and no-op repeat) and added `test_tick_catches_up_older_processing_version_without_garmin_key`, `test_activities_pass_with_no_new_rides_still_catches_up_older_version`, and `test_catch_up_if_needed_is_noop_when_nothing_is_outdated` (without touching `analysis_bundles` directly from `sync`, keeping `tests/test_tables.py` clean).
5. **Version & docs**: bumped to `2.7.2` in `pyproject.toml` and `cyclotron/platform/api.py`; updated `docs/HANDOFF.md` and `docs/TRACKER.md`.

## Checks run
- `ruff format --check .` — passed (410 files already formatted)
- `ruff check .` — passed
- `lint-imports` — 6 kept, 0 broken
- `pytest -q` — full suite: 510 passed, 1 failed (`tests/test_tables.py` caught `analysis_bundles` reference in `test_sync.py`); after fixing `test_sync.py` to mock `analysis.catch_up`, targeted rerun of `tests/test_tables.py`, `cyclotron/sync/tests/test_sync.py`, and `cyclotron/analysis/tests/test_process.py` passed (`26 passed in 54.15s`) — full suite also runs in PR CI.

## Open items
- None. On startup after deploying v2.7.2, `Settings > Event log` will show `Reprocessed N activities to processing version 8`.
