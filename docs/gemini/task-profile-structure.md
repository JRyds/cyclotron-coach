# Task: structured coach profile (v2.4.2)

Name for this task: **profile-structure**. Written by Claude on 17 Dec 2026. **You build, Claude reviews.** Nothing goes
live until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**JP said yes on 17 Dec** ("yes") to the four items below. Do not widen or narrow any item. If something here clashes
with the code, **stop and tell JP**. You cannot read project files, so everything you need is in this file.

Do not write anything about JP's health or care anywhere: not in code, tests, comments, reports, PR text or test data.

## Order: build AFTER ask-first
Start only when `docs/gemini/task-plan-ask-first.md` (v2.4.1) is merged into `claude/project-thread-rtr81y`. Branch
`gemini/profile-structure` from that merged state, never from older code. Ask-first also changes `cyclotron/coach/house.md`,
`methods.md`, `docs/d2/coaching-methods.md`, `cyclotron/coach/tests/test_methods_text.py` (word baselines), `docs/HANDOFF.md`,
`docs/TRACKER.md`, the version lines. Re-read each of these after the merge and edit the merged text; do not copy old text
back. Take the word baselines in `test_methods_text.py` from the merged file, not from this task.

## Why (short)
Today the profile has too many free-text boxes, and "Other activities" is only a name (60 characters) and a note, linked to
nothing. "3 bodyweight sessions a week, 40 minutes" reaches the coach as loose words. Lists (bikes, injuries, goals, other
activities) have no cap; three boxes hold 5,000 characters each. Nothing in the profile grows by itself (each save replaces
the profile as a new version and the old one is kept), but the free text is long, overlaps and cannot be checked.

## Step 0: handover first
Read every file below before you build. Put one line per file on what it says at the top of your report
(`docs/reports/profile-structure.md`), then **carry on building without stopping or waiting for a go-ahead**:
1. `docs/gemini/rules.md` and this file. 2. `docs/HANDOFF.md`, `docs/TRACKER.md`, `docs/reports/plan-ask-first.md`.
3. `cyclotron/athletes/_profile_models.py`, `_profile_clean.py`, `_coach_profile.py`, `_profile.py`, `api.py`, `migrations/0001_athletes.sql`, and `cyclotron/athletes/tests/test_coach_profile.py`.
4. `cyclotron/web/_profile.py`, `web/templates/settings/profile.html`, `web/templates/profile.html`, `web/tests/test_profile_form.py`.
5. `cyclotron/coach/house.md`, `methods.md`, `onboarding.md`, `docs/d2/coaching-methods.md`, `coach/tests/test_methods_text.py`, `coach/_package.py`, `coach/_chat.py`, `coach/_checks.py`.
6. `cyclotron/platform/` (how migrations run), `tests/test_version.py`, `.github/pull_request_template.md`, `tools/pr_check.py`.

## Branch
`gemini/profile-structure`, draft PR into `claude/project-thread-rtr81y`. Do not merge. One part per commit (A to E below),
plus one for version, docs, report.

## A. Other activities become structured rows (`athletes`, `web`)
Replace the `other_activities` section's rows (`name`, `notes`) with:
- `activity`: one of a fixed list `ACTIVITIES`: `strength` ("Strength or bodyweight"), `walking`, `hiking`, `running`,
  `swimming`, `yoga` ("Yoga or mobility"), `other`. The list is one constant in `athletes`, shown on the form, checked in the
  model, and sent to the coach in the section-shape line (house.md).
- `name`: required only when `activity` is `other`, up to 40 characters; empty otherwise.
- `times_per_week`: whole number 1 to 7.
- `days`: optional list of weekdays (the existing `Day` type); when given, its length must not exceed `times_per_week`.
- `minutes`: whole number 10 to 240, usual length of one session.
- `notes`: optional, up to 100 characters.
At most **6 rows**, no two rows with the same activity (and, for `other`, the same name). Form: each row a select, "times a
week" select (1-7), seven day tick boxes, a minutes number box, a short note; saved rows plus one empty row, as the form
does now. Clearing the activity removes the row. Plain labels, no jargon. Take the layout of the existing rows (bikes,
injuries) on the page; do not design anything new.

## B. One notes box instead of three (`athletes`, `web`)
Today three boxes overlap: "Your typical week now" (`current_training.notes`, 600), "Anything else about how you like to
train" (`training_preferences.notes`, 600) and "Anything else the coach should know" (`notes`, 5,000).
- Keep only `notes` ("Anything else the coach should know"), cap **2,000** characters, rows 4.
- Remove `notes` from `CurrentTraining` and `TrainingPreferences` (keep `company`, `style`, `intensity_mix`) and the two form
  boxes. The injuries note (600) stays.
- Background (5,000) and bike fit/biomechanics (5,000) are not merged; see C for their caps.

## C. Caps (`_profile_models.py`, `_profile_clean.py`, `web/_profile.py`, form `maxlength`)
Bikes 5, injuries 8, goals 5, other-activity rows 6. Each bike's fit numbers 1,000 characters (was 5,000); Sport background 2,000
(was 5,000); Bike fit or biomechanics notes 2,000 (was 5,000). Enforce in the model (so coach Accept cards obey it too), in the
form (`maxlength`, and a clear message when a list is full: "You can keep up to 5 bikes."), and in `_profile_clean` (which
trims today; it must **refuse with a message, not silently trim**, any text or list over its cap on a new save).
The cleaning step and the model must agree on one constant per limit (one place in `_profile_models.py`).

## D. Trainer and power source as choices (`athletes`, `web`)
- `trainer`: `smart_trainer`, `rollers`, `basic_trainer`, `none`, `other`; if `other`, `trainer_other` up to 60 characters.
- `power_source`: `trainer`, `power_pedals`, `power_meter_on_bike`, `none`, `other`; if `other`, `power_source_other` up to 60.
- `erg` stays as it is. Plain labels on the form ("Smart trainer", "Rollers", "Basic trainer", "No indoor riding", "Other").
- Anywhere the code reads `indoor_setup.trainer`/`power_source` as text (search `athletes` consumers: `coach`, `web`, ERG
  fallback), change it to the new keys. List the places in the report.

## E. Migration: saved profiles keep their data
Schema version 1 to 2 (`SCHEMA_VERSION` in `_profile_models.py`). Stored versions are never edited; the migration **saves a new
version** (source `migration`; add it to `SOURCES` and to any database CHECK on the source column through a new migration
file `0002_profile_structure.sql`, following how `platform` runs migrations; if conversion needs Python, put it in one function
in `athletes` that runs once per athlete at startup and is safe to run twice). For every athlete's current version:
1. **Notes:** new `notes` = old `notes`, then old `current_training.notes`, then old `training_preferences.notes`, each as its
   own paragraph, separated by a blank line, with no heading. Nothing is dropped; if the result is over 2,000 characters keep
   it whole (the model only checks new saves) and the page shows the normal over-limit message the next time JP saves, so he
   shortens it himself. Same rule for any other stored text now over its new cap: the migration never trims, the old version
   stays in `athletes_coach_profiles`.
2. **Other activities:** each old row becomes a new row when its name matches a list activity by a plain word match, case
   ignored (strength, weights, gym, bodyweight, press-ups, push-ups -> `strength`; walk -> `walking`; hike -> `hiking`; run, jog
   -> `running`; swim -> `swimming`; yoga, stretch, mobility -> `yoga`), else `other` with the old name cut to 40 characters.
   `times_per_week` and `minutes` are unknown for old rows, and numbers must not be invented. So both are optional **only on
   migrated rows** (shown as "not set" on the form); a new save through the form requires both. The old row's
   note and any name text that did not fit go into the row's note (100) and, if longer, into the merged `notes` box as a line
   "Other activity <name>: <note>". More than 6 old rows: keep the first 6 as rows, the rest as lines in `notes`.
3. **Trainer and power source:** map old text by plain word match (smart/kickr/tacx -> `smart_trainer`; roller -> `rollers`;
   none/no -> `none`; trainer -> `trainer`; pedal -> `power_pedals`; else `other` with the old text cut to 60; the part that does
   not fit goes into `notes`). Empty old text -> not set.
4. A profile with no old data stays empty. Running the migration twice changes nothing. An old database from before this task
   must open and migrate in a test (build one in the test from a version-1 profile document).
5. The coach's `coach_profile` action may carry the old shape for a short time (a card the coach wrote before the update, still
   open): on Accept, convert it through the same conversion function instead of failing. Test it.

## F. The coach reads the new rows (`house.md`, `methods.md`, `onboarding.md`, `docs/d2/coaching-methods.md`)
Keep the wording tight; this text is sent in every call. **Cap: house.md + methods.md together grow by at most 90 words
(about 120 tokens)**; if more is needed, cut words elsewhere in the same files and say which.
- `house.md` (where the `coach_profile` section shape is given): the `other_activities` row shape in one line, the activity
  list, the limits (6 rows, 100-character notes), and "ask the athlete for times a week and minutes; never invent them".
- `methods.md`, Planning: one bullet: "The profile's `other_activities` rows say how often and how long the athlete does
  other sessions (and the days, when given). Plan rides around them, keep a hard ride off the day before a long strength
  session, and ask about any row with no times or minutes before you plan." (Edit it to match the merged wording; do not
  contradict the strength bullet from ask-first.)
- `onboarding.md` item 8: ask for each other activity with how often, which days, and how long; the old line "what they do
  now goes in other_activities" stays.
- Update `test_methods_text.py`: new phrases present, word cap respected, baselines named.
- Report the token delta of the whole task per call: words added to house/methods (and the shape change), plus a measured
  profile size before and after for a made-up full profile (use the token counting the repo already uses in tests; if none,
  characters divided by 4 and say so).
Not in this task: placing these sessions on the Calendar, or plan checks against them (a later task; JP agreed it is a later step).

## Tests (made-up athletes only; fake client)
- Model: valid rows; times_per_week 0 or 8 refused; minutes 5 or 300 refused; days longer than times refused; two rows with
  the same activity refused; 7th row refused; `other` without a name refused; migrated row with empty times/minutes accepted
  but the same row refused on a new form save.
- Caps: 6th bike, 9th injury, 6th goal, over-long fit/background/biomechanics/notes each refused with a plain message; the
  form shows the message and keeps what was typed.
- Form: save and reload round trip for rows, tick boxes, trainer and power source choices; the old three note boxes are gone;
  clearing a row removes it.
- Migration: a version-1 profile with notes in all three boxes, three old activities (one `other`, one over 6 rows case),
  trainer and power text -> new shape exactly as in E; run twice; old version still stored; an over-cap migrated text stays whole.
- Open old coach card: Accept converts through the same function.
- Package: the profile JSON the coach receives contains the rows in the new shape and no `current_training.notes`.
- Wording: new phrases, word cap.

## Checks, limits, version
- `ruff format .`, `ruff check .`, `lint-imports` (6 kept, 0 broken), `pytest -q`; real outputs in the report.
- 300 lines a file (150 for `api.py`), tests and templates included. Split a file only along its existing seams.
- Table test: any new table or column named by the existing rule; `athlete_id` on athlete tables; STRICT.
- Version **2.4.2** in `pyproject.toml` and `cyclotron/platform/api.py` (if ask-first is 2.4.1 and merged; otherwise the next
  free number, and say so).
- Click through on a test copy, laptop and phone widths: Settings, What the coach knows: add two rows (one `other`), tick days,
  save, reload; fill every list to its cap and see the message; the first-login profile form; a migrated test profile (build
  one from version-1 data) opens with its data and shows "not set" where times are unknown.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>`.

## Not done until a real call passes
After merge, Claude and JP run one real coach call on JP's server (JP's yes first; about $0.20-0.30): a Plan ahead call, with
a row such as "Strength or bodyweight, 3 a week, Mon/Wed/Fri, 40 min" saved. Claude checks that the coach plans rides around
those days, does not re-ask times or minutes, and does not invent rows. Write under "What I could not check": "A real coach
call with the new rows (Claude and JP check this)."

## Report and handover
1. `docs/reports/profile-structure.md`: files read, each part (A-F) with files and lines, tests, commits, check outputs, the
   list of places that read trainer/power source, words and tokens added, differences from this file, what you could not check.
2. `docs/TRACKER.md` rows (job file, report, branch); `docs/HANDOFF.md` queue item 17 ticked and a section 7 line.
3. Draft PR with the full template: both handover files listed, numbered "click this, expect that" steps, all six boxes true,
   "Visible changes agreed by JP: 17 Dec, 'yes' in the profile structure thread". Only JP can judge: (1) the activity row form
   on his own page, (2) whether the merged notes box keeps what he wrote, (3) the trainer and power choices fit his set-up.
   Wait for CI and "PR rules" green. Do not merge.
4. Tell JP in at most 4 numbered items what only he can judge, ending with Next:.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-profile-structure.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then read every file in Step 0, list them at the top of your report, and build without waiting for a go-ahead.
