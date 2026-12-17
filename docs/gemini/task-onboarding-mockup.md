# Task: onboarding mock-up (clickable, no app code)

Name for this task: **onboarding-mockup**. Written by Claude on 17 Dec 2026. **You build a mock-up, Claude and JP review.**
Nothing here changes the real app.

**JP said yes on 17 Dec** to all six decisions in `docs/drafts/onboarding.md` section 9, and asked for Gemini to make the
mock-up. Do not widen or narrow the draft. If something in the draft clashes with the code or with itself, **stop and tell JP**
in one line, and keep building the rest.

Do not write anything about JP's health or care anywhere: not in the mock-up, sample data, report or PR text.

## What you make
A static, clickable HTML mock-up of the new onboarding **exactly as `docs/drafts/onboarding.md` describes it**:
1. Steps 1 to 8 (section 2), each its own page "Step N of 8" with Back and Next. Step 8 is the read-only check with "Change" links and the "Save and go to Home" button.
2. The Settings > What the coach knows page with steps 2 to 7 as sections, each with its own Save, and the red **Start again** button at the bottom (section 4).
3. The **Start again confirmation page** with the exact words in section 4, the "Type START to confirm" box (the button stays disabled until START is typed; Cancel goes back), and after confirming a landing on step 2.
4. The **"written before your profile changed"** state of an old conversation (section 6): the line, and the replaced reply box ("Start a new conversation" / "Get coaching again"). One small example page is enough.

Every field, label, choice, limit, default, required rule, cap (6 other sessions, 5 days-away rows, 3 goals, 5 injuries, notes 500 characters) and step order comes **from the draft, word for word**. Where the draft has a table, the page has those rows. Show limit messages in plain words when a rule is broken (required field empty, over a cap, over a limit): these are mock-up checks written in small JavaScript, no server.

## Look: v2's own stylesheet, never designed from scratch
JP's rule: layout and style come from **v2's own stylesheet and existing v2 pages**. Do **not** compare with v1.
- Use `cyclotron/web/static/style.css` as it is (link it the way `docs/drafts/mockups/progress.html` does, plus the same small `mockups.css` pattern for anything extra; new CSS only with v2's `:root` variables).
- Copy the structure of today's v2 pages: `cyclotron/web/templates/setup.html`, `profile.html`, `_form.html`, `settings/profile.html`, `settings/coach.html`, `settings/numbers.html`, `base.html` (top bar, menu drawer). Use the same classes the draft names: `_form.html` rows (label beside field on a laptop, above on a phone), `settings-sub` headings, `item-group` boxes for repeated rows, `choice-grid` tick boxes.
- Fictional sample data only. No JP or Sofia data, no keys.

## Mark what changed
On every field or section, mark it against **today's form**, using a small visible tag (a mock-up only badge, easy to switch off with one "Show change tags" tick box at the top of each page): **New**, **Changed** (say how, e.g. "was free text, now a choice"), **Merged** (say into what), **Same as today**. **Removed** things (sport background, who you ride with, how you train, indoor power source, bikes, bike fit, biomechanics) are listed on one page "What was removed" linked from step 2's top, each with the one-line reason from section 3 of the draft. Use section 3 of the draft for the tags.

## Files
- `docs/drafts/mockups/onboarding.html` (the start page: an index with one link per page below, then the pages as `onboarding-step1.html` ... `onboarding-step8.html`, `onboarding-settings.html`, `onboarding-start-again.html`, `onboarding-old-chat.html`, `onboarding-removed.html` in the same folder), plus one small shared `docs/drafts/mockups/onboarding.css` and, if needed, `onboarding.js`. If you prefer one HTML file with sections, that is fine: say so in the report. The folder already holds `progress.html` and `mockups.css`; do not edit those.
- Laptop and phone widths: the pages must work at about 1280 px and 390 px with no sideways scrolling. Check both.
- Serve the folder locally for yourself (as for the Progress mock-up, with `/static/style.css` mapped to `cyclotron/web/static/style.css`). JP will look at it from your local server or from the files, so say in the report how to open it in one line.

## Step 0: handover first, and keep building
Open your first message with one line per file read, and **put the same list at the top of your report**. Then **keep building without waiting for a go-ahead** (JP's agreed change to how Gemini works).
1. `docs/gemini/rules.md` and this file. (Rule 11 in `rules.md` says v1 layout. It is out of date: JP's rule now is v2's own stylesheet and pages, as written above. This file wins.)
2. `docs/HANDOFF.md`, `docs/TRACKER.md`.
3. `docs/drafts/onboarding.md` (the draft, read all of it).
4. `cyclotron/web/static/style.css`, `docs/drafts/mockups/progress.html`, `docs/drafts/mockups/mockups.css`.
5. The v2 templates listed under "Look" above.
6. `.github/pull_request_template.md`, `tools/pr_check.py`, `tests/test_version.py`.

## Branch, PR, push
- Branch `gemini/onboarding-mockup` from `origin/claude/project-thread-rtr81y`. **Push it to GitHub** (`git push -u origin gemini/onboarding-mockup`) after every commit group, so the cloud side can see the mock-up. If your machine has no `gh`, say so in the report; Claude opens the PR.
- Draft PR into `claude/project-thread-rtr81y` with the full template (below). Do not merge.
- One change per commit (for example: steps 1-4, steps 5-8, Settings and Start again, old-chat page and removed page, report). Commits end with `Co-Authored-By: Gemini <noreply@google.com>`.
- **Version:** this is docs and mock-up only, nothing under `cyclotron/` changes, so **do not bump the version**. `tests/test_version.py` only checks that `pyproject.toml` and `platform/api.py` agree, which stays true. Do not touch anything under `cyclotron/` or `tests/`.
- Update `docs/HANDOFF.md` (queue item 17: onboarding mock-up, `gemini/onboarding-mockup`; recent handoff line) and `docs/TRACKER.md` (draft row `onboarding.md`, report row, branch row), as the PR rules require.
- Checks: `ruff format .`, `ruff check .`, `lint-imports`, `pytest -q` all still pass (nothing changes, but run them and report). The size test covers files in the repo: keep each HTML, CSS and JS file at or under 300 lines, splitting pages as needed.

## PR text (full template, no shortcuts)
Start with the two attribution lines Claude's PR uses (copy them from any open PR by Claude). Then the template's sections: **Handover files read** (one line per file with what it says, including `docs/HANDOFF.md` and `docs/TRACKER.md`), **Test steps** (the click-through below, as numbered "click this, expect that" lines), **Checks** (all six ticked honestly; "Layout taken from v1 page: no page changed, mock-up uses v2 stylesheet"; "Visible changes agreed by JP: 17 Dec, six yes in the onboarding draft thread"), **Only JP can judge** (1 to 4 items, each with the reason only he can judge it, for example the wording of the Start again warning, the time-per-day choices, the 7 activity kinds, whether steps 2 to 7 feel like too many screens).

## Click-through checklist (put it in the PR and the report; run it yourself at laptop and phone widths)
1. Open `onboarding.html`. Expect a list of all pages, each with a one-line description.
2. Step 1: leave Name empty, press Next. Expect a plain message and no move. Fill the form (FTP empty) and Next. Expect step 2.
3. Step 1: type an FTP and leave "How do you know" empty. Expect it refused. Expect max HR and its method required.
4. Step 2: press Next with no day ticked. Expect "at least 1 day". Tick Mon and Sat. Expect a time choice for each, default 1 h. Pick "Smart trainer": expect the ERG question to appear. Pick "Other": expect "Which trainer" (40 characters).
5. Step 3: add rows until 6; expect the 7th refused. Pick Strength: expect "Does it tire your legs?". Pick Walking: expect it hidden. Tick more days than "Times a week": expect refusal. Pick the same kind twice: expect refusal.
6. Step 4: add 5 ranges; expect the 6th refused. Enter To before From: expect refusal. Enter a range over 60 days: expect refusal.
7. Step 5: tick "No goal for now": expect goal rows hidden and Next allowed. Add a figure goal (FTP, 30-600) and an event goal; expect the event fields only for events. Add a 4th goal: refused. Leave a date empty: refused. Mark two as Main: only one possible.
8. Step 6: answer No: expect no rows. Answer Yes: expect rows (max 5), "Where exactly" only for Other.
9. Step 7: type 501 characters in notes. Expect refusal and a character counter.
10. Step 8: expect a summary of steps 2 to 7. Click each "Change": expect to land on that step with answers kept, and Next going back to step 8.
11. Back on every step keeps what was typed.
12. "Save and go to Home": expect the mock-up's Home note, not a real app page.
13. Settings page: expect sections for steps 2 to 7, each with its own Save, and the red Start again at the bottom.
14. Start again: expect the confirmation page with the exact draft wording. The button is disabled until START is typed; Cancel returns. Confirm: expect step 2.
15. Old-chat page: expect the "Written before your profile changed" line and the replaced reply box.
16. "What was removed": expect each removed section with its reason.
17. Switch "Show change tags" off and on: expect the tags to hide and show.
18. Phone width 390 px: expect no sideways scroll, label above field, Back and Next reachable on every page.

## Report: `docs/reports/onboarding-mockup.md`
Short. In this order: files read (list, at the top); the pages made; what you decided where the draft was silent (each as "draft silent on X, I chose Y"); any clash or doubt you found in the draft; checks run and results; how to open the mock-up in one line; the branch and commit ids; what you could not check. Push it to `gemini/onboarding-mockup`.

## Do not
- Do not build the real onboarding (no templates under `cyclotron/web/templates`, no routes, no database, no tests). That waits for JP's approval of this mock-up and a separate task file.
- Do not add fields, steps or rules that are not in the draft, and do not drop any. A suggestion goes in the report as a proposal with your recommendation.
- Do not mention treatment, health, or break weeks.
