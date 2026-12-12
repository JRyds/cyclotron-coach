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
- `1f52a8b` Combine Home Your figures into an 8-card 4x2 grid
- `fc9ae19` Shorten Home FTP and CP card footers to eFTP and W' figures only
- `1b21151` Drop Latest date from Home Last night cards
- `9fb5437` Standardise Home cards with inline units, 4-card Last night, and 8-card Your figures
- `26b09bc` Add Breathing history, trend lines, multi-line Fitness/Fatigue/Form, and remove continuous Dated points
- `579fd8c` Add tests for Home 4+8 layout, Breathing rate, chart overlays, and 4a Dated points
- `e1155bd` Add plain-English figure guides and refine Home Fitness, Aerobic, and Durability cards

## Checks run and results

- `ruff format --check .`: passed (`217 files already formatted`)
- `ruff check .`: passed (`All checks passed!`)
- `lint-imports`: passed (`Contracts: 6 kept, 0 broken.`)
- `pytest -q`: passed (`252 passed, 0 failed`, including `tests/test_file_sizes.py`, `cyclotron/web/tests/test_display_fixes.py`, and `cyclotron/web/tests/test_home_charts.py`)
- Local click-through verification (rule 16): tested fresh sign-up + first-login setup on an empty `CYCLOTRON_DATA_DIR`, plus every changed page and the new multi-line/trend charts on populated + seeded preview data at `1440×900` (laptop) and `390×844` (phone) in headless Chrome with visual screenshot inspection. Result: 0 console errors, 0 page errors, 0 error pages, 0 horizontal overflow.

## Open items / notes for review

- **Scope notes on D4 (JP-approved):** JP approved items #21–#29 during local laptop review at `http://localhost:8755/`:
  - `Last night` adds `Breathing rate` (`brpm`, D2 §9) as a 4th card in a 4×1 / 2×2 grid, falls back to the latest available night with a single heading date (`Last night · 10 Dec`) when today hasn't synced yet, and shows inline units.
  - `Your figures` combines `Fitness line` + `Efficiency factor` into `Aerobic fitness` (`+X.X% vs baseline`), removes `Max HR` from Home (kept in `Settings > Your numbers` with its history link) so Home has 8 dynamic cards (4×2 laptop, 2×4 phone), displays `Fitness, fatigue, form` as big headline Fitness + `Fatigue X · Form +Y` footer, and drops the date from `Durability`'s Home card (`20 min after 10 kJ/kg`).
  - Figure history removes `Dated points` from continuous/ride charts (kept on step figures `FTP`, `CP`, `Max HR`), plots `Fitness`/`Fatigue`/`Form` on one chart, adds dashed `Usual load` on `7-day load`, adds dashed `7-day average` trend lines on morning readings and `Weight`, and adds plain-English 3-part guides (`summary` under heading + `What to look for` & `How it's worked out` below the chart) across all 17 figure pop-outs.
  - Claude may want to align those lines in `docs/d4/screens.md` on merge.
- **JP's Tuesday proposals for Claude (science / onboarding — not built on this display branch):**
  - **Aerobic fitness baseline window (D2 §16):** Currently `trends/_aerobic.py` locks the baseline only after 42 calendar days AND ≥5 steady endurance rides. JP noted that a new/returning athlete makes rapid gains during their first 6 weeks of structured training, so averaging all 6 weeks inflates the baseline and hides early gains. Proposal: consider locking the baseline once the athlete completes **5 steady endurance rides over at least 14 days** (preventing 5 back-to-back fatigued days while avoiding a forced 42-day wait).
  - **Onboarding "What next" recommendation:** After setup/details are filled in, guide new athletes (e.g. Sofia) on what gives the strongest starting baseline for ongoing training: **5 steady ~1 h Z2 endurance rides (over 2–3 weeks) + an FTP test + a CP test**, with a brief explanation of why each unlocks better coaching and trends early.
- **Not checked locally (for JP after merge):** live Garmin Personal API sync status dot transitions, live Anthropic key test + real multi-turn coach replies with action cards, real `fitness_colour` green/amber/red transitions after 5+ steady endurance rides, and Safari/iOS touch scrolling on the wide tables and pop-out.
