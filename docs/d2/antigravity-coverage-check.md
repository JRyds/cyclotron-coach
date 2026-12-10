# Antigravity check: is every v1 method in D2?

You have two repos open: JRyds/cyclotron (v1, read `app/`, `app/prompts/` and `docs/ref/coaching-methods.md`) and
JRyds/cyclotron-coach (branch `claude/project-thread-s9esd3`, read `docs/d2/`).

Task: find anything v1 computes, decides or tells the coach that D2 does not carry.

1. Go through every file in v1's `app/` (65 .py files, `routes/`, `prompts/`) and `tools/`.
2. For each figure, threshold, rule or coach instruction you find, check that `docs/d2/sports-science-reference.md`
   or `docs/d2/coaching-methods.md` carries it, or that the coverage table in `docs/d2/v1-coverage.md` says
   why not (screens or plumbing, or "For JP to decide").
3. Check that each row of `docs/d2/v1-coverage.md` is true: the D2 section it names really holds that content.

Report only gaps and wrong rows, as a numbered list: v1 file and line, what it does, what D2 is missing.
Do not suggest dropping or narrowing anything, and do not comment on citations or wording.
