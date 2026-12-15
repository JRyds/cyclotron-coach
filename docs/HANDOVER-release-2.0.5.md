# Handover: release 2.0.5 + milestone 1 diary (Claude, 15 Dec)

Start only after JP says "go". Live branch `claude/project-thread-rtr81y` (every push builds `:preview`, which JP runs).

## Branches to bring in (reviewed 15 Dec, read-only)
- `origin/gemini/display-fixes` (2.0.5 display fixes, Home 4+8 cards, chart trend lines, figure guides): 252 tests, ruff and lint-imports clean.
- `origin/gemini/m1-diary` (calendar month/week views + day pop-up): 247 tests, clean.
- They conflict only in `cyclotron/web/static/style.css`. Merge display-fixes first, then m1-diary.

## Fix list (all technical or JP-reported, no extra yes needed)
1. Indoor NP bug: `cyclotron/analysis/_session.py` `moving()` treats speed 0.0 as stopped on indoor rides. Count indoor
   seconds (or power > 0) as moving; add a test; bump `PROCESSING_VERSION` so rides reprocess.
2. Figure guides (`cyclotron/web/_history_guides.py`, `_history.py` how-texts): rewrite every guide to say only how
   the code works the figure out, plus a "what to look for" line from D2. Remove every UNSOURCED line and fix every
   mismatch in `docs/reports/figure-guides-check.md` (verified against code 15 Dec). No illness hints, no age, no TSS
   Form bands for TRIMP, "weighted average" not "42-day average", FTP/CP describe only what 2.0 does (FTP set by hand;
   no FTP card until milestone 5), EF says last 6 endurance rides.
3. Climb detection: Gemini proposes trimming flat ends before the 500 m / 3% / 1,500 filter (`science/_climbs.py`,
   report `docs/reports/real-ride-check.md` section 4.2). The filter values are already in D2; check the Garmin source
   before changing anything. Short rises (10 m) stay in the terrain sections either way.
4. `trends/_progress.py` `vo2max_series`: fakes v1 objects with SimpleNamespace and reads every bundle per page load.
   Use stored best efforts (`analysis.best_efforts`) instead.

## Hold
- HANDOFF queue items 4a/4b (Gemini building milestone 2 on top of m1): on hold until this release is out.

## Checks and handover
- `/home/user/venv/bin/ruff format . && ruff check . && lint-imports && pytest -q`; files <= 300 lines.
- Click through every changed page yourself at laptop and phone widths (Playwright, demo data) before handover.
- Page layout stays v1's. Handover to JP: short list (max ~4) of what only he can judge, each with a one-line why.
