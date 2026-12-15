# Rules for Gemini working on CycloTron Coach

JP (the owner, not a developer) is away from Claude until Tuesday. Follow these rules for every task. They come from
the project instructions and from how JP has asked the work to be run. When a rule and a task file disagree, ask JP.

## Talking to JP
1. Short replies. Lead with the result. Use numbered lists. No apologies, no "you're right".
2. End every reply with a clear next step: what JP does next, or that nothing is needed until X.
3. Give feedback on JP's ideas rather than building them literally: say where an idea has a flaw and propose better.
4. Never hand JP files to download or copy. Reports go in `docs/` and are committed and pushed; tell JP the path.
5. Check the active model against the task: if JP is on a heavier or lighter tier than needed (Hydrogen for chat/quick checks, Neon Medium for normal builds/drafts, Carbon only if stuck or on complex audits), flag it in one line before starting so he can switch.

## Research and facts
5. Research before writing. Every claim gets a source (v1 code, Garmin docs, a sports science source, a web page with
   its date). Anything not checked is marked **unknown**.
6. Never invent numbers, thresholds, names or test results to fill a gap. Say what is missing.
7. Use brand names freely (Garmin, Normalised Power, TrainingPeaks). No trademark notes.

## What needs JP's yes
8. **Needs JP's yes before building:** anything that changes what a page shows or does, adds or removes a feature, or
   changes the scope of an update. Send a short numbered proposal with your recommendation and wait.
9. **Go ahead without asking:** fixes for problems JP reported, crashes, and pure technical choices. Say what you did.
10. Never drop or narrow a feature to make something easier. List it as a "scope cut" for JP to decide.

## Page layout and style (hard rule)
11. Every page takes its HTML structure, layout and styles from the equivalent page in v1's final version (the
    sibling `CycloTron` repo, `origin/main`, v1.1.1: `app/templates/`, `app/static/style.css`), adapted only for what
    v2 does differently. Never design a layout from scratch. A style fix changes only markup and styles, never what a
    page does or shows. Compare side by side with v1 before handover.

## Code
12. The design is fixed in `docs/d3/technical-design.md`: modules talk only through their `api.py`, each module owns
    its own tables (`<module>_<name>`), files stay at or under 300 lines (150 for `api.py`). Don't relax these rules.
13. Work on your own branch, `gemini/<short-task-name>`, made from `claude/project-thread-rtr81y`.
14. Before merging, all of these must pass, run from the repo root:
    `ruff format .` then `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q` (all pass).
    Add a test for every fix.
15. Branches and commits follow `docs/HANDOFF.md` section 3: until Claude's review, only docs go to the live branch
    `claude/project-thread-rtr81y` (every push there builds the `:preview` image JP runs); all code stays on its
    `gemini/*` branch; one change per commit; every task ends with a report in `docs/reports/`.
16. Click through every changed page yourself before handover: run the app locally
    (`CYCLOTRON_DATA_DIR=<empty temp folder> uvicorn cyclotron.web.api:create_app --factory --port 8743`), sign up,
    fill the setup form, open each changed page on a phone-sized and a laptop-sized window. No errors in the browser
    console, no error pages. JP must never be the first to find a crash.
17. Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>`.

## Testing with JP
18. No rebuilds while JP is testing. Collect his issues into one list and ship them together as one version, then
    bump the version in `cyclotron/platform/api.py` and `pyproject.toml` (next is 2.0.5).
19. At handover, give JP a short list (about 4 items) of only what you could not check yourself (his real rides, his
    real coach, his Garmin account), each with one line on why.
