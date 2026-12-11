# Modularity and claims check (CycloTron Coach 2.0.2)

You are an independent reviewer. Judge how well the cyclotron-coach code base meets the maintainability
quality characteristic of ISO/IEC 25010:2023, using measured figures in the style of ISO/IEC 25023 (each figure
is a count or a ratio you worked out from the code, with the command or method you used). Do not change any code.

## What the project says about itself

- Python app in `cyclotron/`, one package per module. Each module's only public file is `api.py`; everything else is
  private (`_name.py`). The layers and the private-modules rule are in `.importlinter` and checked with
  `lint-imports`.
- Each module owns its own database tables (named `<module>_<name>`, created by the module's `migrations/`).
  `tests/test_tables.py` checks that. Files are meant to stay at or under 300 lines (`tests/test_file_sizes.py`). That limit is the project's own house rule, not a standard: judge file size on analysability, not against the number.
- The design is in `docs/d3/technical-design.md`. Check the code against it; don't take it on trust.
- This is a home app for two people. Judge proportion as well: a finding that only matters for a large team or a
  public product should be marked as such, not counted as a defect.

## What to measure

For each sub-characteristic, give the figures, a score from 1 (poor) to 5 (excellent), and the reason.

1. **Modularity**: imports between modules that bypass `api.py` (run `lint-imports` and also search for
   `from cyclotron.<module>._` across modules); number of modules each module depends on (fan-out) and is used by
   (fan-in); any import cycles; SQL that touches another module's tables; size of each `api.py` (exported names).
2. **Reusability**: logic duplicated across modules (same calculation written twice); pure functions in `science`
   and `fit` that depend on nothing above them.
3. **Analysability**: file sizes (largest 10, count over 300 lines); functions over 50 lines; cyclomatic complexity
   (use `radon cc -s -a cyclotron` if you can install it, otherwise estimate and say so); whether logs and error
   messages say which module failed.
4. **Modifiability**: pick three realistic changes (add a new figure to Home; change the FTP zone percentages; add
   a new Garmin data type) and count the files and modules each would touch.
5. **Testability**: tests per module, modules with no tests, tests that need the network or a real Garmin or
   Anthropic account, and whether `pytest -q` passes as checked out.

Also answer plainly: would an independent reviewer say this code base follows modular design? Where does it fall
short, and is the web module (FastAPI pages in `cyclotron/web/`) split into pages with clear jobs, or is it a dump?

## Part 2: are Claude's claims true?

The owner is not a developer and wants an independent check that what Claude (the AI that built this) told him is
what the code actually does. For each claim below, answer **true**, **partly true** or **false**, with the file and
line or command output that shows it. Do not take comments, commit messages or docs as proof; read the code. Version 1
is in the sibling folder `CycloTron` (app/templates, app/static); version 2 is this repo.

1. Modules only use each other through `api.py`; `lint-imports` reports 6 contracts kept, 0 broken.
2. Each module owns its own tables and no module reads another module's tables (`tests/test_tables.py`).
3. No Python file or template is over the house limit of 300 lines (`tests/test_file_sizes.py`).
4. `pytest -q` passes with 235 tests.
5. Commit 1a7135b ("every page on v1's final layout") changed only page markup, layout and styles. Its only other
   changes are: Settings split into sections at their own addresses (/settings/numbers, coach, profile, rider,
   garmin, log, anthropic), a dot per point on step charts, and the Activities coaching words "Coach note" and "Coach
   asked". Check with `git diff 34991d1 1a7135b` that no saving, calculation or coaching logic changed.
6. After 1a7135b, each v2 page takes its structure from the equivalent v1 page: Home (home.html), Activities
   (activities.html), activity page (activity_page.html), figure history (card.html), Settings (sections.html,
   _form.html, settings/*.html), coach chat (coach_messages.html). Name any v2 page whose layout does not follow v1.
7. The ride label is replaced by "What did you set out to do?" (Unstructured, Easy, Steady, Hard, Test), and Test
   offers all six tests from `science/_protocols.py`. Trends, the heart-rate check, comparable rides and typical rides
   use the ride data's kind (`analysis` module), not the athlete's answer.
8. The off-day box is gone, every ride counts in the trends, and the answer to the heart-rate question ("anything
   going on?") is sent to the coach as a note in its package.
9. A change in Settings > Your numbers applies from today, earlier rides keep their figures, and the trends are
   worked out again afterwards.
10. Migration `activities/migrations/0002_intent.sql` maps old labels: endurance to steady; tempo, sweet spot,
    threshold, VO2 max and anaerobic to hard; group, gran fondo, brevet and commute to unstructured; tests unchanged.
11. The old `web/_more.py` is split into files by page, and the figure chart (`web/_chart.py`, `static/chart.js`) is
    written fresh, not copied from v1. Files taken from v1: `web/_icons.py` (said in its docstring),
    `templates/_form.html`, and `static/style.css` (v1's file unchanged, with v2 additions only at the end).
12. The agreed 2.0.2 items are built: figure history chart with axes and a cursor pop-out; Settings > Your numbers
    with zones and the copy-to-Garmin prompt; read-only rider profile; one help line for every coach setting,
    intensity mix and ERG option; Home sync line with warnings for sync errors, missing numbers and storage; profile
    form without limits on bikes, injuries, goals and other activities; Garmin and Anthropic key help with a key test
    button; version number in Settings.
13. Version 2.0.3 (commit "Version 2.0.3"): Activities is v1's list (sport filter row; figures per sport as v1:
    ride Distance, Time, Avg Speed, Total Ascent, Normalized Power; walk/run/hike Distance, Time, Avg Pace, Total
    Ascent; strength Time, Work Time, Avg HR; coaching state on the line under the name). Home says "Last night" and
    its latest activities use the same rows as Activities (last 5). A figure's history opens as a pop-out (Home
    cards, Your numbers, See also) that closes on an outside tap, the close button, Esc or Back, and /history still
    works as its own page. The top bar stays on screen when scrolling. Nothing else changed in what pages do.

List every claim that is false or only partly true at the top of the report, before Part 1's findings.

## Report

Write the report to `docs/reviews/modularity-report.md`:

- Part 2 first: a table of the 13 claims (true, partly true, false) with the evidence for each.
- A summary table: sub-characteristic, score 1-5, key figures.
- Findings, numbered, each with file and line, the figure behind it, severity (high, medium, low) and a suggested
  fix. Mark findings that drop or narrow a feature as "scope cut" so the owner decides; don't recommend them as fixes.
- The commands you ran.

Then commit the report and push it to the same branch with the message "Modularity and claims check report". Reply in the
chat only with "Report pushed", the claims table and the summary table.
