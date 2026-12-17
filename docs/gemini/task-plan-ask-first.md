# Task: ask first, then plan (v2.4.1)

Name for this task: **plan-ask-first**. Written by Claude on 17 Dec 2026. **You build, Claude reviews.** Nothing goes
live until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**JP said yes on 17 Dec** ("forget 2, go") to the items below. Do not widen or narrow any item. If something here
clashes with the code, **stop and tell JP**. You cannot read project files, so everything you need is in this file.

Do not write JP's health, illness or care anywhere: not in code, tests, comments, reports, PR text or test data.
Where this file says "the athlete's own background", it means whatever the profile already holds.

## Why (short)
JP ran a real Plan ahead call on v2.4.0 (about $0.21). The plan mostly passed, but:
1. The coach drew the plan and only then asked questions that would have changed it (strength days, other
   activities). JP: asking after the plan is "cockeyed". The questions must come first.
2. The reply was one big block of text.
3. The reply still named the athlete's care and called a week a rest week. JP is fed up with that. The coach must
   plan around it **silently** (use what the profile already says; never name or discuss it).
4. The 3-minute rule does not cover steps measured by distance or calories.
5. Check that "What the coach saw" lists refused tries; check the VO2 rep and easy-ride targets against a low FTP.

Dropped (not bugs): "Two weeks to 27 Dec" and "Week of 14 December" are correct (the window is this week from Monday
plus next week). Do not touch them.

## Step 0: handover first
Open your first message with one line per file on what it says:
1. `docs/gemini/rules.md` and this file. 2. `docs/HANDOFF.md`, `docs/TRACKER.md`, `docs/gemini/task-plan-fixes.md`.
3. `cyclotron/coach/house.md`, `methods.md`, `docs/d2/coaching-methods.md`, `cyclotron/coach/tests/test_methods_text.py`.
4. `cyclotron/coach/_schema.py`, `_checks.py`, `_flow.py`, `_chat.py`, `_store.py`, `_view.py`, `_plan_checks.py`, `_plan_part.py`.
5. `cyclotron/calendar/_check_steps.py` and its tests.
6. `cyclotron/web/templates/_thread.html`, `_cards.html`, `saw.html`, `web/static/style.css` (`.bubble`), `web/_coach_chat.py`.
7. `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py`.

## Branch
`gemini/plan-ask-first` from `origin/claude/project-thread-rtr81y` (v2.4.0 or later). Draft PR into
`claude/project-thread-rtr81y`. Do not merge. One part per commit (A to E below), plus one for version, docs, report.

## A. Ask first, in code (`coach/_schema.py`, `_checks.py`, `_chat.py`, `_store.py`, `web/`)
How it works: a plan chat reply is **either** questions **or** a plan card, never both.
1. `Reply` gets `questions: list[str]` (default empty; each 1-300 chars; at most `MAX_QUESTIONS`, the existing ceiling,
   which is not a target). Description for the coach: "Planning chat only: every question whose answer would change the
   plan, one short question each. No `action` in the same reply."
2. Check (in `_checks.reply`, same refusal path as every other check, so it uses the **existing one retry**
   (`TRIES = 2`); add no new loop, no new retry): refuse with "Ask your questions first, or send the plan, not both."
   when `questions` is not empty and `action` is not empty. Refuse `questions` on any call kind other than `plan`
   (plain message: "Questions belong in a planning chat only."). Questions count in the voice check like `text`.
3. Store `questions` in the coach message's body next to `figures` and `choices`. Show them under the message text as
   a numbered list inside the same bubble (`_thread.html`; no new styles beyond a list margin if needed).
4. No code rule forces the coach to ask: when nothing would change the plan it plans at once (see wording below).
   The tests below prove the order; the real-coach test proves the behaviour.

## B. Coach wording (`house.md`, `methods.md`, and the same `methods.md` changes in `docs/d2/coaching-methods.md`)
Use these words. Keep wording tight: this text is sent in **every** call.

**methods.md, Planning**: replace the Strength bullet ("Strength: ask the athlete which days they lift ...") with
"- Strength: ask which days they lift and how the legs feel before you plan, as above, and plan rides around the answer."
Add at the end of Planning:
- "Ask before you plan. When the athlete asks for a plan, your first reply has no plan card: put every question whose answer would change the plan in `questions` (days they lift, other activities, days off, how the legs feel), one short question each, and write the plan only after they answer. Never ask what the profile, notes, figures or earlier answers already show. If nothing would change the plan, plan at once. If drawing the plan raises one more question, ask it and send the plan after the answer."

**methods.md, How you write** (add):
- "Write a chat or plan reply as three or four short paragraphs, each separated by a blank line. A reply with questions is one sentence, then the questions."

**methods.md, Never** (add):
- "Never name, discuss or hint at the athlete's health, medical care or its schedule, and never call a week a "rest week" (say "easier week"), in any reply, card summary or reason. Use what the profile says to plan around it quietly."

**house.md**: in the `chat` stage line add: "In a planning chat, send `questions` and no `action`, or send the `action` and no `questions`; never both."

Update `test_methods_text.py`: new phrases present; old Strength bullet gone; word baselines with named constants for
this task. **Cap: methods.md + house.md together grow by at most 150 words (about 200 tokens).** If the wording needs
more, cut words elsewhere in the same files and say which. Report words and tokens added per call.

## C. Voice check additions (`coach/_checks.py` `voice_problems`)
Refuse, ignoring case, any user-visible text (reply `text`, `questions`, card summary, reason, week reasons) that holds
"rest week" or "treatment". One constant list; the message names the field and what to remove, in one plain sentence.
Tests use made-up text only.

## D. 3-minute rule for steps measured by distance or calories (`calendar/_check_steps.py`)
Without ERG (`ride_settings.erg` not true; unknown counts as off), refuse every step whose `duration_kind` is
`distance` or `calories`, inside repeats too, with or without a target. Message: "Without ERG every step must last at
least 3 minutes. Use time steps of 3 minutes or more, not distance or calories." Same rule for JP's own workout
builder (JP: "no step under 3 minutes ever in non-ERG workouts"). With ERG on, both kinds stay allowed. `lap_press`,
`hr_*` and `power_*` ends are not measured by time and stay as they are. List the places that change in the report.
Also add "distance and calorie steps are refused without ERG" to the `<workout>` line in `house.md` (one short clause).

## E. Checks you only report on (build only what is stated)
1. **What the coach saw.** A request retried after a refusal must list both tries ("Refused" mark on the first) and the
   total. Add a test for it. Then answer in the report: when both tries are refused and nothing is saved, are those
   tries visible anywhere (event log, What the coach saw)? If a call's cost is not shown anywhere, add one event log
   line with the call kind and token total (small change); otherwise change nothing.
2. **VO2 rep and easy-ride targets.** Find where the plan prompt (`house.md`, `methods.md`, `_plan_part.py`, the
   worked example) gives or implies power targets for easy rides and VO2-type reps. JP's real FTP is low (80 W) and his
   best recent ride was about 83 W for 17 minutes, yet the coach planned reps at 110-120% of FTP. **Do not change any
   wording or number.** In the report write a short proposal: where the numbers come from, what 110-120% means in
   watts at FTP 80 W, and one or two options (for example send the best recent power for 5, 8 and 20 minutes in the
   plan part and cap rep targets by it) with a recommendation. Claude decides after the report.
3. **Paragraph display.** Confirm in a browser (laptop and phone) that a message with blank lines shows as separate
   paragraphs in the Coach chat bubble (`.bubble` already uses `white-space: pre-wrap`). Fix only if it does not.

## Tests (fake client only; no real coach, no key)
- Wording: each new phrase present; old Strength bullet gone; word cap respected.
- A reply with `questions` and no `action` is accepted and shown as a numbered list; `questions` are stored.
- A reply with `questions` **and** a plan `action` is refused with the new message; with a fake client that returns it
  twice, exactly **2 calls** are made, then the existing `CoachError` (no third call, nothing saved).
- A plan thread: questions reply first, athlete answers, plan card reply accepted (two calls in order).
- `questions` outside a `plan` call is refused.
- "rest week" and "treatment" refused in text, summary, reason and questions; a clean reply accepted.
- Distance and calorie steps refused without ERG (also inside a repeat, also with a target), accepted with ERG; time
  steps under 180 s still refused; the builder shows the new message.
- What the coach saw lists a refused try and an accepted try with the total.
- A message with blank lines renders as separate paragraphs.
Use made-up athletes and rides only.

## Checks, limits, version
- `ruff format .`, `ruff check .`, `lint-imports` (6 kept, 0 broken), `pytest -q`; real outputs in the report.
- 300 lines a file (150 for `api.py`), tests and templates included.
- Version **2.4.1** in `pyproject.toml` and `cyclotron/platform/api.py`.
- Click through on a test copy, laptop and phone widths: a plan chat with a questions reply (use `tools/seed_plan_card.py`
  or a fake client), then a plan card reply; the workout builder with a distance step (refused, no ERG) and with ERG on.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>`.

## Not done until a real call passes
After merge, Claude and JP run one real Plan ahead call (JP's yes; about $0.20-0.30 for the questions reply plus the
plan reply; JP runs it, say so in the PR). Claude checks: the first reply asks all questions that would change the plan
and has no card; no question the profile already answers; three or four short paragraphs; no naming of health, care or
rest weeks; plan after the answers fits the size and hard-session caps. Write under "What I could not check":
"A real Plan ahead call (Claude and JP check this)."

## Report and handover
1. `docs/reports/plan-ask-first.md`: files read, each part with files and lines, tests, commits, check outputs, words
   and tokens added per call, answers to E1-E3, the E2 proposal, differences from this file, what you could not check.
2. `docs/TRACKER.md` rows (job file, report, branch); `docs/HANDOFF.md` queue item 16 ticked and a section 7 line.
3. Draft PR with the full template: both handover files listed, numbered "click this, expect that" steps, all six boxes
   true, "Visible changes agreed by JP: 17 Dec, 'forget 2, go' in the test thread". Only JP can judge: (1) the
   question list in a real plan chat, (2) the paragraph look, (3) distance and calorie steps refused without ERG,
   (4) that the coach no longer names his care. Wait for CI and "PR rules" green. Do not merge.
4. Tell JP in at most 4 numbered items what only he can judge, ending with Next:.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-plan-ask-first.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
