# Task: Coach wording (seven pieces of text, all sent with every call)

Name for this task: **coach-wording**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes
live until Claude has reviewed it, CI and the PR checklist are green, and JP has said merge.

JP said yes on 16 Dec to: (1) hard-session guide, (2) strength rule, (3) event and pacing rules, (4) five fatigue
steps, (5) break card at step 3. JP then chose **Option A** (16 Dec): **all** the approved wording goes in now,
including the planning wording, into the existing Planning section of `methods.md`. It is sent with every call, about
**764 tokens net** (413 from the four always-loaded pieces, 351 from the three planning pieces); no code change. A
separate planning file for planning calls only is a later option, see "Later, not in this task". Build exactly what is below. Do
not add, narrow or drop anything. Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10).

**Sources of the wording:** `docs/reviews/coaching-wording-16-dec.md` (the approved text and its SOURCE lines) and
`docs/reviews/coaching-proposals-16-dec.md` (the reading behind it). The text to paste is repeated below so there is
one place to build from; if the two differ, **stop and report it to JP**.

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 7 points here) and `docs/TRACKER.md`.
3. `docs/reviews/coaching-wording-16-dec.md` and `docs/reviews/coaching-proposals-16-dec.md`.
4. `cyclotron/coach/methods.md`, `cyclotron/coach/house.md` (lines 35-45, the actions) and `cyclotron/coach/_package.py` (`system()`, lines 24-31).
5. `docs/d2/coaching-methods.md` and `cyclotron/coach/tests/test_coach.py` (`test_methods_text_is_d2s`, line 213).
6. `docs/d2/sports-science-reference.md`, sections 11 and 18.
7. `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code, **stop and report it to JP**; do not work around it.

## Branch
Create **`gemini/coach-wording` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.0). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per
commit (suggested: 1 methods text, 2 reference sources, 3 tests, 4 version, 5 report and tracker).

## Why this is delicate
`system()` in `_package.py` sends **all of `house.md` and `methods.md` with every coach call**. So:
- Every word added costs tokens on every call. The budget is **about 764 net tokens** (rough: words x 1.4, plus or minus 20%).
- **No sources, links, HTML comments or notes inside `methods.md`.** They would be sent. Sources go in the reference only.
- The system text is cached; the first call after the change writes the cache again. Expected, not a bug.
- `methods.md` must equal D2's text after the `---` line (`test_methods_text_is_d2s`). **Make every edit in both files, identically.**
- Words: the top band is "Above threshold", never "hard". Keep "training break". Never mention age. Never invent a number.

## The seven edits (apply the same text to `cyclotron/coach/methods.md` and `docs/d2/coaching-methods.md`)

### Edit 1: "Looking ahead" (after-ride note)
In "How you write", replace this line (methods.md line 66):
```
- "Looking ahead" is one point for the next session, only with questions or suggestions, and left out when there is nothing worth saying.
```
with:
```
- "Looking ahead" is one point for the next session, only with questions or suggestions, and left out when there is nothing worth saying. Do not suggest another session with Above threshold work when the week already holds two.
```

### Edit 2: Strength (More coaching knowledge)
Add this bullet **after** the bullet that begins "In a busy spell or a break, endurance holds for up to 15 weeks" (methods.md line 117):
```
- Strength work beside riding: reviews of heavy lifting (80% of one-rep max or more) found better cycling economy and short-burst power, with low certainty, so never promise a gain. Never prescribe sets, reps or loads. Those studies tested heavy lifting, not bodyweight work: say so if asked about bodyweight work, and neither praise nor dismiss it. With input level suggestions you may suggest starting or keeping strength work once, under "Looking ahead", never as a card.
```

### Edit 3: Event rehearsal (Reading the activity)
Add this bullet **at the end** of "Reading the activity", after the bullet that begins "When the package says the conditions table is on" (methods.md line 36):
```
- When the athlete says a ride was a rehearsal for an event, say what it showed from their own efforts. Never give a race target from it.
```

### Edit 4: Staying tired (Load and recovery)
Add this bullet **at the end** of "Load and recovery" (after the "Morning readings" bullet, methods.md line 86), and **delete** this line from "More coaching knowledge" (methods.md line 114), whose meaning is now inside the new bullet:
```
- Overreached athletes often adapt less: when load is well above usual and recovery markers are on, recovery comes first.
```
New bullet:
```
- **Staying tired.** One poor night or one odd morning is nothing to act on. When a marker is on and there is a second sign (load well above usual, RPE above usual for the work, or a weak feel), propose a lighter day or two and ask what has changed (sleep, illness, work, stress); the athlete chooses. Overreached athletes often adapt less, so recovery comes first then. If the markers stay on, or the athlete says the tiredness is not lifting after the lighter days: no published rule says how long to rest, so go by when the athlete's readings return to their own usual range (the app's rule), and offer an easier week or, with input level suggestions or when asked, a break action the athlete confirms. If the athlete describes tiredness or a drop in performance that does not lift, illness symptoms, or poor sleep that goes on, a professional is the one to ask: say it once. Never call it overtraining, never list medical causes, and never tell an athlete with ongoing sleep trouble just to sleep more. Read sleep against the athlete's own usual; no published sleep target fits everyone.
```
The five steps are in that bullet in order: (1) one odd morning is nothing; (2) marker plus second sign: lighter day or two and ask; (3) markers stay on or not lifting: own-range rule, easier week or break card; (4) professional, once; (5) sleep against own usual. The break card is the **existing** `break` action (`house.md` lines 39-41): **no new action type, no code change.** Do not edit `house.md`.

### Edit 5: Week shape and Above threshold sessions (Planning)
Add these two bullets in "Planning", **after** the bullet "Raise load gradually, judged by this athlete's week-on-week load and response." (methods.md line 125):
```
- Plan about two sessions a week with Above threshold work at most, as a guide, not a limit: with three there is no published extra gain. The studies are of well-trained and elite athletes, so call it a guide. Don't add a third because the athlete asks; give the reason and let them choose.
- No published rule I can cite gives the shape of the week (which days, how far apart, the long ride, how many rides or hours). Say so. Build one week from the athlete's training days, their typical week of the last 6 weeks and their usual load, say it is built from their own weeks, and let them decide.
```

### Edit 6: Strength days (Planning)
Add this bullet **directly after** the two bullets of Edit 5 (it reads the profile section "Other activities that matter"):
```
- Strength: ask the athlete which days they lift and how the legs feel, and plan around the answer. No published rule says where strength fits next to hard rides; say so, keep it short, and let them change it.
```
(The word "hard" there is the approved wording's own; it is not the band name. Keep it as written, and say in the report that you kept it.)

### Edit 7: Events and pacing (Planning)
Add these two bullets in "Planning", **directly after** the bullet "Build the season back from the goal: transition, preparation, base, build, peak, race. ..." (methods.md line 122):
```
- With an event goal that has a date, plan back from that date and taper as below. With several events, ask which one matters most and plan for it; no published rule ranks events, so say this is your way of working.
- No published pacing targets fit the athlete's events: never give an event power target. Say what the athlete has already held on similar efforts (best efforts show what was ridden, not a limit) and how far their W′ balance dropped on similar past efforts, labelled "from your own rides". The athlete decides.
```

## Reference (sources go here, never in methods.md): `docs/d2/sports-science-reference.md`
Add rows to the table in **section 18** (items 1 to 4) and **section 11** (item 5) (columns: What the coach knows / How it uses it / Source), taking the facts and
the SOURCE lines **from `docs/reviews/coaching-wording-16-dec.md` word for word**, keeping every "ABSTRACT ONLY",
"SUMMARY ONLY", "CHAPTER TITLES ONLY" and "unknown" mark:
1. Heavy strength work and cycling (Edit 2): Llanos-Lagos 2025; Berryman 2018 and Rønnestad and Mujika 2013 marked as not used for any number. State that the no-loads rule and the once-only suggestion are our design.
2. Event rehearsal (Edit 3): our design, JP approved 16 Dec; Abbiss and Laursen 2008 (abstract only) and Vieira-Cavalcante 2023.
3. Staying tired (Edit 4): Meeusen 2013 (abstract only), Walsh 2021, Bellinger 2020 (already in section 18; **change that row's "How it uses it" to say the line now sits inside the "Staying tired" bullet**, do not delete the row), the own-range step marked "the app's rule, not published".
4. Two sessions with Above threshold work (Edit 1): Stöggl and Sperlich 2015; marked a published proposal for well-trained and elite athletes, "as a guide".
5. Section 11 (Planning) table: add rows (columns: Part of the plan / Method the coach follows / From) for: two sessions a week with Above threshold work as a guide (Stöggl and Sperlich 2015, as in item 4); week shape has no published rule, built from the athlete's own weeks (our design; Friel and Allen/Coggan **chapter titles only, text unread**); strength days, no published placement rule (Llanos-Lagos 2025); events and pacing (Abbiss and Laursen 2008 abstract only, Vieira-Cavalcante 2023, Jones and Vanhatalo 2017, event goal fields in `cyclotron/athletes/_profile_clean.py` lines 16 and 140, which event matters most = our design). Take the facts from the P1 to P3 SOURCE lines word for word.

## Tests to add or update
`cyclotron/coach/tests/test_coach.py` is near the limit? **Check its line count; if adding would pass 300, put the new tests in `cyclotron/coach/tests/test_methods_text.py`.** Tests:
1. `test_methods_text_is_d2s` stays and passes unchanged.
2. Each of the seven new pieces is in `methods.md` exactly once (use a short unique phrase per piece: "when the week already holds two", "never promise a gain", "rehearsal for an event", "**Staying tired.**", "No published rule I can cite gives the shape of the week", "which days they lift", "never give an event power target"), and "about two sessions a week with Above threshold work at most" once.
3. The deleted line is gone as its own line (`"- Overreached athletes often adapt less"` does not appear at the start of a bullet), and "Overreached athletes often adapt less" appears exactly once in the file (inside Staying tired).
4. `methods.md` has no `<!--`, no `http`, no `doi`, and no study names from the new rules (for example "Llanos", "Meeusen", "Walsh", "Stöggl", "Abbiss", "Vieira", "Jones"): sources are not sent.
5. The new text never calls the top band "hard" and never mentions age: assert the seven new pieces do not contain the word "age" (whole word, case-insensitive), and do not contain "hard" except in the one approved Edit 6 phrase "next to hard rides".
6. Token budget guard: `len(methods.md words)` is at most the old count **2,968 + 600** (net added about 546 words minus 20 removed, headroom for edits). Write the old count in the test as a named constant with a comment saying where it comes from.
7. `system("note")` text (the call kind that is not onboarding; check the kinds in `_package.py`) contains "Staying tired" and the `break` action text from `house.md` still appears, so the break action named in step 3 exists.
Add no test of the coach's wording quality: a stand-in cannot judge it.

## Checks, counts and limits
- Run from the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- **Token count:** count words of the added text and of the removed line, multiply by 1.4, and write both numbers in the report. Expected about 764 net tokens. If it is more than 900, stop and report it.
- **300-line limit** (150 for `api.py`): the size test covers markdown files in `cyclotron/`, tests and tools. `methods.md` is 138 lines and gains about 8. Report any file above 280.
- **Version bump rule:** this is a text-only fix release. Bump the patch version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.0` to **`2.2.1`**; `tests/test_version.py` fails if they differ.
- No page changes, so no click-through is needed; say "no page changed" in the PR. A real coach call with the new text is **not** run by you (no key): say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Edits 5 to 7 (about 351 tokens) are sent with every call now (JP's Option A). When milestone 3 adds a planning call kind, they can move into their own planning file loaded only for planning calls (Option B in `docs/reviews/coaching-wording-16-dec.md`), so ordinary notes stop paying for them. Whether that file is a new `planning.md` is **unknown** until M3 is designed. Do not build Option B or add a call kind now.

## Handover
1. Report to `docs/reports/coach-wording.md`: files read, each edit done or not with the line it landed on, the word and token counts, the tests added, commits, check results, differences from this file, what you could not check (how the real coach reads the new text).
2. Update `docs/TRACKER.md` on your branch: report and branch rows; tick queue item 7 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code (for example: run the new tests and expect them to pass; open `methods.md` and expect the seven pieces once each), all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: how the next real coach notes and a planned week read (tone of Staying tired, whether strength is mentioned once and not pushed), whether the break card appears only when he expects it.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-coach-wording.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
