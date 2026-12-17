# Report: onboarding mock-up (`gemini/onboarding-mockup`)

## Files read
1. `docs/gemini/task-onboarding-mockup.md`: task brief for the clickable HTML onboarding mock-up, v2-stylesheet look rule, change tags, 18-point click-through checklist, and handover rules.
2. `docs/gemini/rules.md`: Gemini working rules (note: task file overrides rule 11 so layout uses v2's own stylesheet and pages).
3. `docs/HANDOFF.md`: roles, branch/commit rules, queue item 17 (`gemini/onboarding-mockup`), and recent handoffs.
4. `docs/TRACKER.md`: live tracker for drafts, reports, queue items, and open branches.
5. `docs/drafts/onboarding.md`: full approved draft (17 Dec 2026) for steps 1–8, comparison with today's profile, Start again, JSON shape, old-notes rule, Sofia's login, tests, and JP's six yes decisions.
6. `cyclotron/web/static/style.css`: v2 stylesheet, `:root` palette/spacing/type variables, `.form-row`, `.settings-layout`, `.item-group`, `.choice-grid`, `.chat`, `.bubble`.
7. `docs/drafts/mockups/progress.html` and `docs/drafts/mockups/mockups.css`: reference pattern for linking `/static/style.css` and adding minimal mockup-only CSS using v2 `:root` variables.
8. `cyclotron/web/templates/base.html`, `setup.html`, `profile.html`, `_form.html`, `settings/profile.html`, `settings/coach.html`, `settings/numbers.html`, `sections.html`, `coach.html`, `_thread.html`: existing v2 page markup and Settings/chat shell structure.
9. `cyclotron/web/_setup.py`, `cyclotron/web/_profile.py`, `cyclotron/web/_common.py`, `cyclotron/web/_sections.py`, `cyclotron/athletes/_coach_profile.py`: today's `ZONES` list, `HELP` texts, Settings nav order, and profile defaults.
10. `.github/pull_request_template.md`, `tools/pr_check.py`, `tests/test_version.py`: PR template sections, automated PR check rules, and version-sync test.

## Pages made
All files live under `docs/drafts/mockups/` and every file is at or under 234 lines (below the 300-line cap). Nothing under `cyclotron/` or `tests/` was touched, and `progress.html` / `mockups.css` were left untouched.

- `onboarding.html` (68 lines): index page listing all 12 mock-up pages with one-line descriptions, plus "Show change tags", "Fill sample data", and "Clear draft" controls.
- `onboarding-step1.html` (145 lines): Step 1 of 8 — Your account and Garmin (all 13 fields, choice dropdowns for FTP/max HR "how do you know", required/limit checks).
- `onboarding-step2.html` (84 lines): Step 2 of 8 — Your week (7 day checkboxes, per-ticked-day time dropdown defaulting to `1 h`, trainer choice, conditional `Which trainer` and ERG mode, link to `What was removed`).
- `onboarding-step3.html` (76 lines): Step 3 of 8 — Other regular sessions (up to 6 rows, no duplicate kinds, conditional `Which activity` for Other and `Does it tire your legs?` for Strength/Running/Hiking, days <= times/week check).
- `onboarding-step4.html` (76 lines): Step 4 of 8 — Days away (up to 5 future ranges, From >= today, To >= From, max 60 days per range).
- `onboarding-step5.html` (76 lines): Step 5 of 8 — Goals ("No goal for now" tick box, up to 3 goals, figure/event/something-else conditional fields, required date after today, single Main radio).
- `onboarding-step6.html` (76 lines): Step 6 of 8 — Injuries (required Yes/No, up to 5 rows, conditional `Where exactly` for Other, 100-char note).
- `onboarding-step7.html` (76 lines): Step 7 of 8 — How the coach works with you (today's help texts, defaults, 500-char notes box with live counter and over-limit refusal).
- `onboarding-step8.html` (142 lines): Step 8 of 8 — Check and save (read-only summary of steps 2–7 with `Change` links returning to step 8 on Next, "Save and go to Home" revealing the mock-up Home note).
- `onboarding-settings.html` (161 lines): Settings > What the coach knows (v2 `sections.html` layout with steps 2–7 as sections, each with its own Save button and unchanged-save detection, plus red Start again button at the bottom).
- `onboarding-start-again.html` (77 lines): Start again confirmation page with exact draft section 4 wording, `Type START to confirm` guard, Cancel back to Settings, and Confirm clearing steps 2–7 (keeping step 1) and landing on step 2.
- `onboarding-old-chat.html` (92 lines): Old conversation cutoff state showing the exact "Written before your profile changed..." line, superseded open card, and replaced reply box ("Start a new conversation" for Coach chat; "Get coaching again" for a ride).
- `onboarding-removed.html` (84 lines): "What was removed" page listing all 6 dropped sections and the 4 replaced/merged items with their reasons from section 3.
- Shared assets: `onboarding.css` (136 lines, v2 `:root` variables only), `onboarding-store.js` (187 lines), `onboarding-forms-a.js` (206 lines), `onboarding-forms-b.js` (234 lines).

## Decisions where the draft was silent
- Draft silent on Back on Step 1: I chose a Back button that keeps typed values in draft storage and returns to `onboarding.html` (the mock-up index).
- Draft silent on whether onboarding starts blank or prefilled: I chose blank/defaults for steps 1–7 so empty-field validation can be tested immediately, with a "Fill sample data" button in the mock-up bar and fictional sample data (Alex Mercer) preloaded in `onboarding-settings.html` until Step 8 is saved.
- Draft silent on whether Step 5 allows 0 goals when "No goal for now" is unticked: I chose to refuse with a plain message ("Add at least one goal, or tick 'No goal for now'").
- Draft silent on radio vs dropdown for Step 6's required Yes/No: I chose two `.choice` radio buttons side by side so neither is pre-selected and both are one tap.
- Draft silent on how to prevent browser `maxlength` from hiding the 501-character error on Step 7: I omitted HTML `maxlength` on Notes so typing 501 characters shows `501 / 500 characters` in red and refuses Next with a plain message.

## Clashes, doubts, and JP's review edits (17 Dec)
- Minor wording detail in Step 5 (`event_type`): the choices list `"Sportive or gran fondo"` while the Default column says `"Sportive"`. Mapped the default to `"Sportive or gran fondo"`.
- **JP's 7 mock-up review edits (applied in second pass on `gemini/onboarding-mockup`, for Claude to fold into `docs/drafts/onboarding.md`):**
  1. **Other regular training (Step 3 & Settings):** dropped the free-text `Note` box so Step 3 stays purely structured.
  2. **Holidays & time off (Step 4 & Settings):** renamed from "Days away", added a clear plain-English explanation of when to use it, and wired date fields to open the calendar picker on click (`showPicker()`).
  3. **Training goals (Step 5 & Settings):** added **Brevet** to Event type; renamed `By (date)` → **Date**; cleaned up all step titles and labels across Steps 1–8.
  4. **Current injuries (Step 6 & Settings):** dropped "In the past" so only current injuries/pain that affect riding now are stored (prevents AI over-focus on healed past issues).
  5. **All dropdowns:** replaced multi-option wall-of-text help paragraphs with a single short live description underneath each `<select>` that updates for whichever option is currently selected.
  6. **Overall polish:** set "Show change tags" **off by default** (opt-in toggle) and tightened card/section hierarchy.
  7. **Settings title:** renamed "What the coach knows" → **Athlete profile**.
- **Question for Claude (from JP):** Does knowing the event type (e.g. Brevet vs Race vs Time trial) actually change how `methods.md` builds training? Right now `methods.md` tapers two weeks before an event date but has no event-type-specific training rules — either add event-type guidance to `methods.md` or drop `Event type` if unused.

## Checks run and results
- `ruff format .`: `341 files left unchanged` (exit 0)
- `ruff check .`: `All checks passed!` (exit 0)
- `lint-imports`: `Contracts: 6 kept, 0 broken.` (exit 0)
- `pytest -q`: `461 passed, 1 warning` (exit 0)
- Click-through checklist (all 18 items) run in a live browser at **1280×800** and **390×844** against `http://127.0.0.1:8754/onboarding.html`: **18/18 PASS**, zero console errors, no sideways scrolling (`scrollWidth <= 390` on every page), labels above fields on phone (added a `@media (max-width: 40em)` stack rule for `.day-time-row` after the check so every weekday label also sits above its time dropdown on phone).

## How to open the mock-up
Serve from the repo root with `/static/` mapped to `cyclotron/web/static/` (currently running locally at `http://127.0.0.1:8754/onboarding.html`): `python -c "import http.server, os; ..."` or open `http://127.0.0.1:8754/onboarding.html` while the local server is running.

## Branch and commit ids
- Branch: `gemini/onboarding-mockup` (pushed to `origin/gemini/onboarding-mockup`)
- Commits:
  - `6864dfb` Add onboarding mock-up shell, index, and steps 1-4
  - `0164355` Add onboarding mock-up steps 5-8
  - `71b78c3` Add onboarding mock-up Settings and Start again pages
  - `4158596` Add onboarding mock-up old-chat and removed-sections pages
  - Plus this docs/report commit (`HANDOFF.md`, `TRACKER.md`, `docs/reports/onboarding-mockup.md`).
- Note: `gh` CLI is not installed on this machine, so Claude opens the draft PR into `claude/project-thread-rtr81y` using the PR text below.

## What I could not check
1. How the 8-step flow feels to JP as a real rider (whether steps 2 to 7 feel like the right pace or too many screens).
2. Whether the wording of the Start again warning, the time-per-day choices (`30 min` to `4 h or more`), and the 7 activity kinds feel natural to JP.
3. Opening the GitHub draft PR directly (`gh` is not installed on this machine).

---

## Ready-to-paste draft PR text (for Claude)

Written by Gemini (`gemini/onboarding-mockup`) from `docs/gemini/task-onboarding-mockup.md`.
Reviewed and opened as a draft PR by Claude.

## Handover files read
- `docs/HANDOFF.md`: roles, branch/commit rules, queue item 17 (`gemini/onboarding-mockup`), and recent handoffs.
- `docs/TRACKER.md`: live tracker for drafts, reports, queue items, and branches.
- `docs/gemini/rules.md`: Gemini working rules (with rule 11 overridden by the task file to use v2's own stylesheet).
- `docs/gemini/task-onboarding-mockup.md`: brief for the clickable HTML onboarding mock-up, change tags, 18-item click-through checklist, and handover requirements.
- `docs/drafts/onboarding.md`: full approved onboarding draft (17 Dec 2026) with all 8 steps, comparison table, Start again wording, old-notes rule, and JP's six yes decisions.
- `cyclotron/web/static/style.css`: v2 stylesheet, `:root` tokens, and form/settings/chat layout classes.
- `docs/drafts/mockups/progress.html` and `docs/drafts/mockups/mockups.css`: reference pattern for linking `/static/style.css` and adding minimal mockup CSS.
- `cyclotron/web/templates/base.html`, `setup.html`, `profile.html`, `_form.html`, `settings/profile.html`, `settings/coach.html`, `settings/numbers.html`, `sections.html`, `coach.html`, `_thread.html`: existing v2 markup copied for layout consistency.
- `cyclotron/web/_setup.py`, `cyclotron/web/_profile.py`, `cyclotron/web/_common.py`, `cyclotron/web/_sections.py`, `cyclotron/athletes/_coach_profile.py`: today's time zones, help texts, and defaults.
- `.github/pull_request_template.md`, `tools/pr_check.py`, `tests/test_version.py`: PR template, check script, and version test.

## Test steps
1. Open `onboarding.html`. Expect a list of all 12 pages, each with a one-line description.
2. Step 1: leave Name empty, press Next. Expect a plain message and no move. Fill the form (FTP empty) and press Next. Expect step 2.
3. Step 1: type an FTP and leave "How do you know your FTP?" empty. Expect refusal. Expect max HR and its method required.
4. Step 2: press Next with no day ticked. Expect "at least 1 day". Tick Mon and Sat. Expect a time choice for each, default `1 h`. Pick "Smart trainer": expect the ERG question to appear. Pick "Other": expect "Which trainer" (40 characters).
5. Step 3: add rows until 6; expect the 7th refused. Pick Strength: expect "Does it tire your legs?". Pick Walking: expect it hidden. Tick more days than "Times a week": expect refusal. Pick the same kind twice: expect refusal.
6. Step 4: add 5 ranges; expect the 6th refused. Enter To before From: expect refusal. Enter a range over 60 days: expect refusal.
7. Step 5: tick "No goal for now": expect goal rows hidden and Next allowed. Add a figure goal (FTP, 30–600) and an event goal; expect event fields only for events. Add a 4th goal: refused. Leave a date empty: refused. Mark two as Main: only one possible.
8. Step 6: answer No: expect no rows. Answer Yes: expect rows (max 5), "Where exactly" only for Other.
9. Step 7: type 501 characters in notes. Expect refusal and a `501 / 500 characters` counter.
10. Step 8: expect a summary of steps 2 to 7. Click each "Change": expect to land on that step with answers kept, and Next going back to step 8.
11. Back on every step keeps what was typed.
12. "Save and go to Home": expect the mock-up's Home note, not a real app page.
13. Settings page: expect sections for steps 2 to 7, each with its own Save, and the red Start again at the bottom.
14. Start again: expect the confirmation page with the exact draft wording. The button is disabled until `START` is typed; Cancel returns. Confirm: expect step 2.
15. Old-chat page: expect the "Written before your profile changed" line and the replaced reply box.
16. "What was removed": expect each removed section with its reason.
17. Switch "Show change tags" off and on: expect the tags to hide and show.
18. Phone width 390 px: expect no sideways scroll, label above field, Back and Next reachable on every page.

## Checks
- [x] Content check done: every label, number and explanation checked against the draft, stored data and code; anything unsourced removed.
- [x] Tests pass (ruff, lint-imports, pytest).
- [x] Clicked through every changed page at desktop and phone width.
- [x] Layout taken from v1 page: no page changed, mock-up uses v2 stylesheet. Compared side by side.
- [x] Visible changes agreed by JP: 17 Dec, six yes in the onboarding draft thread.
- [x] docs/TRACKER.md updated (every draft, report and branch with its state).

## Only JP can judge
1. Whether steps 2 to 7 feel like the right pace or too many screens. Why only JP: only the rider going through onboarding can judge the screen-by-screen feel.
2. The exact wording of the Start again warning page. Why only JP: only the owner can judge whether the warning is clear and reassuring enough before deleting coach history.
3. The time-per-day choices (`30 min`, `45 min`, `1 h`, `1 h 30`, `2 h`, `3 h`, `4 h or more`) and the 7 activity kinds on Step 3. Why only JP: they are our own choices and need to match how he thinks about his week.
4. Whether the change tags and "What was removed" list make it easy to review what changed from today's profile form. Why only JP: he is reviewing the mock-up to approve the real build.
