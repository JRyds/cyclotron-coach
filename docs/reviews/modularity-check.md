# Modularity check (CycloTron Coach 2.0.2)

You are an independent reviewer. Judge how well the cyclotron-coach code base meets the maintainability
quality characteristic of ISO/IEC 25010:2023, using measured figures in the style of ISO/IEC 25023 (each figure
is a count or a ratio you worked out from the code, with the command or method you used). Do not change any code.

## What the project says about itself

- Python app in `cyclotron/`, one package per module. Each module's only public file is `api.py`; everything else is
  private (`_name.py`). The layers and the private-modules rule are in `.importlinter` and checked with
  `lint-imports`.
- Each module owns its own database tables (named `<module>_<name>`, created by the module's `migrations/`).
  `tests/test_tables.py` checks that. Files are meant to stay at or under 300 lines (`tests/test_file_sizes.py`).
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

## Report

Write the report to `docs/reviews/modularity-report.md`:

- A summary table: sub-characteristic, score 1-5, key figures.
- Findings, numbered, each with file and line, the figure behind it, severity (high, medium, low) and a suggested
  fix. Mark findings that drop or narrow a feature as "scope cut" so the owner decides; don't recommend them as fixes.
- The commands you ran.

Then commit the report and push it to the same branch with the message "Modularity check report". Reply in the
chat only with "Report pushed" and the summary table.
