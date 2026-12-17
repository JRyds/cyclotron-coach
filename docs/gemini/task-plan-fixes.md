# Task: plan fixes from JP's first real plan (v2.4.0)

Name for this task: **plan-fixes**. Written by Claude on 17 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**JP said yes on 17 Dec** to all 30 build items of the investigation (project file
`reviews/plan-card-investigation-17-dec.md`, summarised below; you cannot read project files, so everything you need
is in this file). Do not widen or narrow any item. If something here clashes with the code, **stop and tell JP**.

Do not mention JP's health or treatment anywhere: not in code, tests, comments, reports, PR text or test data.

## Why (short)
JP's first real Plan ahead call (17 Dec) worked, but: the coach wrote figure paths in brackets ("(day.usual_load)"),
called workouts "A" and "B", told JP "no published rule I can cite" and "you decide", used 1-minute efforts without a
target to get round the 3-minute rule (the refusal message only named steps *with* a target, so the retry dropped
the targets), planned three times his recent riding, and used % of an FTP that was far above what his rides show.
The card added "Because of your typical week of the last six weeks." to every week, says "Every step is listed below"
with no list, and draws a 45-55% and a 55-65% step almost the same height. Our tests used a fake coach, so none of
this showed.

## Step 0: handover first
Open your first message with one line per file on what it says:
1. `docs/gemini/rules.md` and this file. 2. `docs/HANDOFF.md`, `docs/TRACKER.md`.
3. `cyclotron/coach/house.md`, `methods.md`, `docs/d2/coaching-methods.md`, `cyclotron/coach/tests/test_methods_text.py`.
4. `cyclotron/coach/_checks.py`, `_flow.py`, `_plan.py`, `_plan_checks.py`, `_plan_part.py`, `_package.py`, `_client.py`, `_store.py`, `migrations/`.
5. `cyclotron/calendar/_check_steps.py`, `_limits.py`, `_figures.py`, `_accept_plan.py`, `api.py`.
6. `cyclotron/web/_plan_card.py`, `_workout_chart.py`, `_calendar_plan.py`, `_profile.py`, templates `_plan_card.html`,
   `_step_chart.html`, `calendar.html`, `profile.html`, `saw.html`, and the Settings "Your numbers" page.
7. `cyclotron/analysis/_store.py` (`cp_from_rides`, `best_efforts`), `cyclotron/activities/_store.py` (`list_items`, `hidden`),
   `cyclotron/athletes` (`settings_on`, profile models), `cyclotron/trends/_days.py` (`estimated_ftp`).
8. `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py`.

## Branch
`gemini/plan-fixes` from `origin/claude/project-thread-rtr81y` (v2.3.2). Draft PR into `claude/project-thread-rtr81y`.
Do not merge. One part per commit (A to H below), plus one for version, docs and report.

Numbers marked **(our own)** are our choices, not published values; JP judges them after the build. Use them exactly.

---

## A. Coach text (`house.md`, `methods.md`, and the same `methods.md` changes in `docs/d2/coaching-methods.md`)
Use these words. Line numbers are at 1a0976a.

**methods.md replacements**
1. Line 5, from "Coach in an autonomy-supportive way" to the end of the line → "Decide as a coach and give the
   reason in one sentence; the athlete can reply to change anything. Never hand a decision back ("you decide", "up to
   you", "your call") and never offer two versions of the same plan. Acknowledge the athlete's view when they give one."
2. Line 88: "propose a lighter day or two and ask what has changed (sleep, illness, work, stress); the athlete
   chooses." → "plan a lighter day or two and ask what has changed (sleep, illness, work, stress)." In the same line,
   "no published rule says how long to rest, so go by when" → "go by when", and delete " (the app's rule)".
3. Line 92: "The athlete decides; nothing changes without their yes." → "Nothing changes until the athlete updates it in Settings."
4. Line 125: delete "; no published rule ranks events, so say this is your way of working" (end the sentence after "plan for it").
5. Line 126: delete "The athlete decides."
6. Line 130 whole bullet → "- Plan at most two sessions a week with Above threshold work. If the athlete asks for a third, say in one sentence why two is the plan."
7. Line 131 whole bullet → "- Build each week from the athlete's training days and their riding in the last 6 weeks (`plan.ride_minutes_by_week`). Never plan more riding minutes in a week than `plan.max_week_ride_minutes`."
8. Line 132 whole bullet → "- Strength: ask the athlete which days they lift and how the legs feel, and plan rides around the answer."
9. Line 134: "propose more time ... explain why, and let the athlete choose." → "plan more time in the zone or more repeats than last time, with the reason in one sentence."
10. Line 135: delete "No published rule gives block lengths; say so."
11. Line 137: delete "This is our way of working, not a published rule; say so."

**methods.md additions** (end of "How you write"):
- "Never write a figure's path, a workout key or a section number in the text; name things in plain words."
- "Never mention sources, studies, published rules or "our way of working" to the athlete. These rules are for you."
- "In a chat or plan reply use at most three numbers (dates and workout lengths don't count). Say morning readings in words and keep them true to the markers, for example "resting heart rate has been above your usual this week"."

**methods.md additions** (end of "Planning"):
- "Easy rides of 30 minutes or less are one step with one target."
- "A plan reply says in a few sentences what the plan does and why, about 150 words. The card shows the days and steps: don't list them again."
- "When `plan.ftp_check.on` is true, the FTP in force is well above what the rides show: say so once, suggest updating it in Settings, and give power targets only for Low aerobic work until it changes."

**house.md**
- "Citing figures": add "Paths go only in `figures` lists, never in `text`, a note, a card summary or reason, or a week reason."
- `plan` bullet: workout keys are `w1`, `w2`, ... (`w` and a number 1-99). In text, call each workout by its `name`.
- After the `<workout>` definition: "Without ERG (`ride_settings.erg` not true), every step with `duration_kind`
  `time` lasts at least 180 seconds, whatever its type, with or without a target."
- Change the worked example's key and any `"A"` in the plan shape to `w1`; the example's recover steps become 180 s
  (it must still pass with ERG off under the new rule in B).
- Add one line on what `plan.ride_minutes_by_week`, `plan.max_week_ride_minutes`, `plan.above_threshold_rides_by_week`
  and `plan.ftp_check` are, and that `day.usual_load` and `load` count every sport, walks included.

Update `test_methods_text.py` (phrases, word baselines with a named constant for this task). Report words and tokens.

## B. The 3-minute rule for every step
`calendar/_check_steps.py` `athlete_problems`: without ERG, refuse **every** step (any type, inside repeats too) with
`duration_kind == "time"` and `duration_s < NON_ERG_MIN_S`, with or without a target. New message: "Without ERG every
step must last at least 3 minutes. Use longer efforts and recoveries, not steps without a target." This also applies to
JP's own workout builder (JP agreed: "the 3-minute rule for every step"). ERG unknown counts as off (as now), but see G3.

## C. Code checks on what the coach writes (`coach/_checks.py`, `_plan.py`, `_plan_checks.py`)
1. **Voice check** on every text the athlete sees: reply `text`; note headline, opening, summary, section titles and
   bodies, conditions, looking_ahead; action summary and reason; plan week reasons. Refuse when the text holds
   (a) any token like `word.word(.word)` whose `cited_path` is in `known`; (b) any of these, ignoring case: "you decide",
   "up to you", "your call", "published", "our way of working", "my way of working"; (c) a workout key (`\bw[1-9][0-9]?\b`).
   Message names the field and what to remove, in one plain sentence.
2. **Workout keys** must match `^w[1-9][0-9]?$` (`CoachPlan.workouts`); plain message if not.
3. **Plan reply length:** a reply carrying a `plan` action has at most **200 words** in `text` (our own; the wording asks for about 150).
4. **Plan size:** for each ISO week of the plan, riding minutes = cycling minutes already ridden that week (not hidden)
   + planned minutes of every session in that week from today on after the plan is applied (missed sessions not
   counted). Refuse if above `plan.max_week_ride_minutes`. Message gives the cap in minutes.
5. **Hard sessions:** for each ISO week, rides already counted by `_ride_above_threshold` + planned workouts with
   `intent == "hard"` or any step whose power target `high_pct` is above 105. Refuse above 2.
6. The retry text and final `CoachError` keep working with these messages (300-character cut on the final one).

## D. Plan inputs (`coach/_plan_part.py`)
1. `LOOKBACK_DAYS` 14 → 42; the check message and `typical_week` rule follow ("in the last 6 weeks").
2. `ride_minutes_by_week`: the 6 ISO weeks before the current one plus the current one, cycling only, hidden excluded: `{"2026-11-09": 0, ...}`.
3. `max_week_ride_minutes` = max(**60**, round(**1.5** x the largest of those weeks)) (our own: 1.5 is methods.md's "well above"; 60 is a floor so a rider back from a gap can still ride).
4. `above_threshold_rides_by_week`: the count for each ISO week in the plan window (future days count 0), replacing `this_week_above_threshold_rides`.
5. `ftp_check`: `{"on": bool, "ftp": <in force>, "from_rides": <trends estimated_ftp value>}`; on when FTP > **1.2** x the estimate (our own). `on` false and `from_rides` null when there is no estimate.

## E. FTP line on Settings > Your numbers
Under the FTP row, when the D5 check is on, one line: "Your rides suggest about {from_rides} W (95% of your best
20 minutes on {date})." No line when off. Layout from v1's equivalent settings row; no new styles.

## F. Plan card and Calendar (`web/`)
1. Week lines: "Week of 14 December: {reason}." Delete the "Because of ..." sentence (`_plan_card.py` 29-44).
2. Under each added workout's chart, list every step on its own line: "{name} · {duration} · {target}" (repeats shown
   once as "4 x" with their steps indented). Then the hidden "Every step is listed below." is true. Workout page unchanged.
3. Bar height by zone, not by %: power steps at the zone of the target's middle % (7 levels, `science.POWER_PERCENTS`),
   HR steps at their zone (5 levels); height = level / levels x 100%. A step with no target gets a hatched bar at the
   lowest level (new class, colours from the existing palette).
4. Plain step names on CycloTron pages only: Warm-up, Work, Recovery, Rest, Cool-down, Other; targets "Power ..." for
   "Custom Power ...", "No target" for "No Target". Keep stored values and anything meant for Garmin export unchanged;
   list every place you changed in the report.
5. Calendar band (`calendar.html` 55): show only the summary line, the reason, Accept/Decline and a link "See the
   plan" to the card's Coach chat thread. The full card stays in Coach chat.
6. Week and period "planned" time (`_calendar_plan.planned_seconds`) leaves out missed sessions.

## G. Data and forms
1. `analysis.cp_from_rides` leaves out hidden activities (through `activities.api`; keep the import contracts).
2. Profile form, Other activities name: `maxlength="60"` with a visible "Up to 60 characters" hint, and a field error
   instead of the silent cut in `web/_profile.py` 52. Injuries: one Yes/No question "Any injuries or niggles?"; No sets
   `none: true`; Yes shows the list as now. Layout from the existing form rows.
3. ERG: when `ride_settings.erg` is null, `athletes.settings_on` uses the profile's `indoor_setup.erg`, so the check and
   the package agree.

## H. What the coach saw and the event log
1. Every coach call made for one request, refused tries included, is linked to the saved package (new nullable column
   or table by migration, with a migration test on an old database). "What the coach saw" lists them all with a
   "Refused" mark, and a total line: tokens, and for `claude-opus-5-5` only, "about $X" at $4 input, $20 output,
   $0.20 cache read and $5 cache write per million tokens (Anthropic price list, read 17 Dec 2026; one named constant).
2. Event log refusal lines name the call kind ("Coach plan reply refused"), not the stage.

## Tests (fake client only; no real coach, no key)
One or more per item: every methods/house change (phrases present, removed phrases gone); 3-minute rule (a 2-minute
no-target recover refused without ERG, accepted with ERG; the new message); each voice-check case refused and a clean
reply accepted; key format; 200-word cap; plan size over and under the cap, with a missed session not counted; hard
sessions 2 accepted, 3 refused; plan part new fields and 42-day lookback; ftp_check on and off; Settings line shown
and hidden; week line has no "Because of"; step list rendered; bar heights for 45-55% and 55-65% differ by one level;
no-target hatched class; plain names on the card and the workout page; compact band with link; planned time without
missed; hidden ride left out of CP from rides; 60-character error and injuries Yes/No; ERG fallback; refused calls
shown with total; event log wording. Use made-up athletes and rides only.

## Checks, limits, version
- `ruff format .`, `ruff check .`, `lint-imports` (6 kept, 0 broken), `pytest -q`; real outputs in the report.
- 300 lines a file (150 for `api.py`), tests and templates included; split files rather than squeeze.
- Version **2.4.0** in `pyproject.toml` and `cyclotron/platform/api.py`.
- Click through on a test copy, laptop and phone widths: plan card (seed with `tools/seed_plan_card.py`), Calendar band,
  workout page, profile form, Settings > Your numbers, What the coach saw. No console errors.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>`.

## Not done until a real call passes
Passing tests do not finish this. After merge, Claude and JP run one real Plan ahead call (JP's yes, about $0.30) and
Claude checks: no paths, keys, sourcing talk or "you decide"; at most three numbers; every timed step 3 minutes or more
without ERG; plan within the size and hard-session caps; card matches the text; refused tries shown. Write under
"What I could not check": "A real Plan ahead call (Claude and JP check this)."

## Report and handover
1. `docs/reports/plan-fixes.md`: files read, each part with files and lines, tests, commits, check outputs, words and
   tokens added or removed per call, differences from this file, what you could not check.
2. `docs/TRACKER.md` rows (job file, report, branch); `docs/HANDOFF.md` queue item 15 ticked and a section 7 line.
3. Draft PR with the full template: both handover files listed, numbered "click this, expect that" steps, all six
   boxes true, "Visible changes agreed by JP: 17 Dec, Coach chat thread 'Investigate the 30 plan card problems'".
   Only JP can judge: (1) the 1.5 / 60-minute plan cap, (2) the 1.2 FTP check, (3) plain step names, (4) the 200-word cap.
   Wait for CI and "PR rules" green. Do not merge.
4. Tell JP in at most 4 numbered items what only he can judge, ending with Next:.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-plan-fixes.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
