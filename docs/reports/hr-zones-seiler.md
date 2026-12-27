# Report: Sports-science % Max HR zones (`v2.7.1`)

Date: 27 Dec 2026
Branch: `gemini/hr-zones-seiler` (from `claude/project-thread-rtr81y` at `936a5f4`)

## What was done
1. **Replaced Garmin default HR zones (`cyclotron/science/_zones.py`):**
   - Changed `HR_PERCENTS` from `(50, 60, 70, 80, 90)` to `(55, 72, 82, 87, 92)` (Olympiatoppen 5-zone % max HR scale; matches Seiler 2010 IJSPP Table 1 upper four cutoffs, keeping Olympiatoppen's 55% Z1 floor so easy spins and walks stay inside Z1).
   - Changed `HR_NAMES` from `("Warm Up", "Easy", "Aerobic", "Threshold", "Maximum")` to `("Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max")`.
   - Kept half-up rounding and boundary-goes-higher rules unchanged.
2. **Activity reprocessing & downstream callers:**
   - Bumped `PROCESSING_VERSION` from `7` to `8` in `cyclotron/analysis/_process.py` so stored rides reprocess on the next sync.
   - Kept HR-only intensity bands in `_process.py` (`Below Z1 + Z1–Z2` <82%, `Z3–Z4` 82–92%, `Z5 + Above max` ≥92%), matching Power's `Z1–2 / Z3–4 / Z5+` split and Stöggl & Sperlich (2015) >90% max HR high-intensity threshold.
   - Verified `cyclotron/analysis/_hr_check.py` (reads `bundle["hr"]["hr_zones"]`, now Z3+ from 82% max HR) and all 11 files in `cyclotron/coach/knowledge/` (none hardcodes Garmin HR zone %s or names; `ride_note.md:45` remains accurate).
   - Updated Settings > Your numbers Garmin Connect note (`cyclotron/web/templates/settings/numbers.html`) to clarify custom `% of max HR` cutoffs should be copied into Garmin Connect.
   - Bumped version to `2.7.1` in `pyproject.toml` and `cyclotron/platform/api.py`.
3. **Tests & documentation:**
   - Added `DIFFERENT` entries for `HR_PERCENTS` and `HR_NAMES` in `tests/test_annex_constants.py`.
   - Updated HR zone expectations in `cyclotron/science/tests/test_zones.py`, `cyclotron/science/tests/test_ride_parts.py`, `cyclotron/web/tests/test_activity_extras.py`, `cyclotron/web/tests/test_settings_pages.py`, and `cyclotron/web/tests/test_plan_fixes_ui.py`.
   - Updated `docs/d2/sports-science-reference.md` §3, §16, and Sources (recorded Olympiatoppen / Seiler 2010 source, removed Garmin HR zone table/link, documented HR-only band mapping).
   - Updated `docs/HANDOFF.md` and `docs/TRACKER.md` (live `v2.7.0` / PR #57, `v2.7.1` in PR, and M4 direct `python-garminconnect` push instead of Intervals.icu).
4. **Separate commit — 3 pre-existing date-sensitive tests fixed:**
   - `cyclotron/web/tests/test_workouts.py`: replaced hardcoded `"2026-12-20"` (now in the past on 27 Dec 2026) with `max(date(2026, 12, 20), date.today() + timedelta(days=4))` and passed `date.today()` to `calendar.sessions(...)`.
   - `tests/test_plan_slice5_e2e.py` and `tests/test_plan_slice6.py`: derived `week_start` from `target_day` instead of `today` so Sunday runs (when `target_day` falls on next Monday) include the week containing `target_day`.

## Checks run
- `ruff format --check .` — passed (408 files already formatted)
- `ruff check .` — passed
- `lint-imports` — 6 kept, 0 broken
- `pytest -q` — `509 passed, 1 warning` (2m37s; includes `test_annex_constants.py` and `test_file_sizes.py`)
- Browser click-through (local preview server against temp empty `CYCLOTRON_DATA_DIR`, FTP 250 W, max HR 201 bpm, desktop `1280x800` and phone `390x844`):
  - `/settings/numbers`: verified updated Garmin Connect copy note and all 5 HR zone rows (`Zone 1 Recovery | 55-72% | 111-144 bpm` through `Zone 5 VO2 Max | 92-100% | 185-201 bpm`). Zero console errors. Desktop: zero horizontal overflow. Phone: HR zones table fits cleanly (`342.8px` within `374.8px`), pre-existing `10.4px` page overflow caused by the untouched Power zones table (`369.34px` wide; clips right edge of `375 W and up`).
  - `/activities/1` Zones tab: verified all 5 HR zone bars with new names and bpm ranges (`111-144` through `185-201 bpm`). Zero console errors, zero horizontal overflow at both desktop and phone widths.

## Open items
- Pre-existing `10.4px` horizontal overflow on `/settings/numbers` at `390x844` width caused by the Power zones table (untouched by this PR).
- Real-ride reprocessing happens automatically on the next sync after deploying `v2.7.1` (`PROCESSING_VERSION = 8`).
