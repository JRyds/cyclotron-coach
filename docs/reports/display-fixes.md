# Report: Task d — Display fixes (2.0.5)

- **Date:** 12 Dec 2026
- **Branch:** `gemini/display-fixes` (branched from `claude/project-thread-rtr81y`, pushed to `origin`, not merged — held for Claude's Tuesday review)
- **Version:** `2.0.5` (`cyclotron/platform/api.py`, `pyproject.toml`)
- **Audit table:** `docs/gemini/display-issues.md`

## What was done

Ran a live side-by-side comparison of every v2 page (`2.0.4`) against v1 (`CycloTron` `origin/main`, `1.1.1`) at laptop (`1440×900`) and phone (`390×844`) widths, recorded 20 fixes and 4 proposals in `docs/gemini/display-issues.md`, received JP's approval on all 24 items, and built them one logical fix per commit on `gemini/display-fixes`:

1. **History & charts (#1, #2, #12, #13, #21):** replaced Linux-only `%-d` in `_history.py`; stopped direct `/history/{key}` pages from opening a pop-out over themselves; added per-figure decimal precision and tighter Y-axis scaling for Efficiency Factor; removed repeated figure heading inside the chart panel (`Over time`) and switched `Dated points` to `table-scroll wide`; added `trends.vo2max_series`, `/history/vo2max`, and linked Home's Cycling VO2 max card.
2. **Home (#8, #9, #10, #11, #22, #23):** formatted `Resting HR` and `HRV overnight` as whole numbers; added v1's fallback to the latest available night (`Latest, <date>`) when today hasn't synced yet; laid out `Last night` as a 2-column grid on phone widths (3 columns on laptop); restored `fit-{{ colour }}` on Fitness line, singular/plural on Efficiency factor ride count, and en-dash `–` for missing figures; formatted `For you` break prompts with readable dates (`2 Dec to 11 Dec`); removed repeated `Intensity mix` card title and placed the 3 bands side by side on laptop.
3. **Activities & Activity page (#14, #15, #16, #17, #24):** preserved `sport` and `hidden=1` across filter and toggle links; added an inline `Unhide` button beside hidden rows; replaced raw FIT sport names (`TRAINING`) and hardcoded `"ride"` wording with v1's sport labels and nouns (`Strength`/`session`, `Walking`/`walk`, `Running`/`run`, `Cycling`/`ride`); styled `Save without coaching` and `Hide this activity` as clear `secondary` buttons with spacing; wrapped Reply `Send` in `.choices`; replaced `"above"` with `"in Your log"`; added v1's `data-opens-log` handler so tapping the intent chip opens folded `#log-edit`.
4. **Coach chat & What the coach saw (#3, #4, #18):** isolated `white-space: pre-wrap` to `.bubble-text` so action cards inside coach bubbles render without phantom whitespace or indented buttons; added standard spacing below standalone `section.gcard`; added a back link, comma-formatted token counts, and `table-scroll wide` to `/saw/{id}`.
5. **Settings & shell (#5, #6, #7, #19, #20):** fixed 5-column `.log-table` layout on laptop (`Result` nowrap) and phone (`Detail` full-width) and sorted merged events newest-first; restored v1's `table-scroll wide` (no 20 rem vertical clipping), `<table class="kv">` tables, green `yes` dot, compact dates, and whole-number recovery ranges on `What your rides show`; computed default `set_hr` from `max_hr` on `Your numbers` so it never falsely says `"Set your max HR first."`, added spacing under `Save`, and kept phone zone values on one line; capitalized Coach settings dropdown options; restored v1 status dots on Garmin key and Anthropic key pages and `"Paste your key"` when empty; highlighted `Home` in the drawer on `/history/*` and vertically aligned bare checkboxes in `.form-row`.

## Commits on `gemini/display-fixes`

- `1d71c4d` Fix history date formatting on Windows and direct-page pop-out links
- `6a4a2a5` Fix figure history chart scale, decimal places, duplicate heading, and points table
- `1b5ae8f` Add Cycling VO2 max figure history and link its Home card
- `287e852` Fix Home Last night formatting, latest-day fallback, and phone 2-column grid
- `0619ab2` Fix Home card polish, readable break dates, and Intensity mix layout
- `6434b9f` Preserve Activities sport and hidden filters and add inline Unhide button
- `fdc6a2a` Fix Activity page sport labels, button styling, spacing, and chip toggle
- `3b9583f` Fix Coach chat action card whitespace and Conversations card spacing
- `9e95abe` Add back link, comma-formatted tokens, and wide scroll table on What the coach saw
- `526a324` Fix Event log 5-column layout on laptop and phone and sort newest first
- `5b29cd1` Match v1 layout on Settings > What your rides show
- `e3ba727` Fix Settings > Your numbers set HR fallback, Save spacing, and phone zone tables
- `6e3b995` Match v1 status dots and field labels in Settings > Coach, Garmin, and Anthropic
- `6786439` Highlight Home on figure history pages and align form-row checkboxes
- `bba0bd6` Add tests for 2.0.5 display fixes and approved proposals
- `435cbb5` Bump version to 2.0.5

## Checks run and results

- `ruff format --check .`: passed (`215 files already formatted`)
- `ruff check .`: passed (`All checks passed!`)
- `lint-imports`: passed (`Contracts: 6 kept, 0 broken.`)
- `pytest -q`: passed (`248 passed, 0 failed`, including `tests/test_file_sizes.py` and 8 new tests in `cyclotron/web/tests/test_display_fixes.py`)
- Local click-through verification (rule 16): tested fresh sign-up + first-login setup on an empty `CYCLOTRON_DATA_DIR`, plus every changed page on populated test data at `1440×900` (laptop) and `390×844` (phone) in headless Chrome with visual screenshot inspection. Result: 0 console errors, 0 page errors, 0 error pages, 0 horizontal overflow; verified VO2 max pop-out opens on both widths and direct `/history/ftp` navigates without opening a modal over itself.

## Open items / notes for review

- **Scope note on D4:** Proposals #21–#24 were explicitly approved by JP (`21) yes`, `22) yes`, `23) yes`, `24) yes`). Proposal #23 changes `Last night` from showing `"No data from Garmin"` whenever today hasn't synced yet to falling back to the latest available night labelled `"Latest, <date>"` (still showing `"No data from Garmin"` when no health data exists); Claude may want to update that line in `docs/d4/screens.md` on merge.
- **Not checked locally (for JP after merge):** live Garmin Personal API sync status dot transitions, live Anthropic key test + real multi-turn coach replies with action cards, real `fitness_colour` green/amber/red transitions after 5+ steady endurance rides, and Safari/iOS touch scrolling on the wide tables and pop-out.
