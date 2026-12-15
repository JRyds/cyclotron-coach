# Task: Activity page extras (seven missing items)

Name for this check: **activity-page-extras**. JP said yes on 15 Dec 2026 to adding these seven items to the Activity
page. They were agreed in `docs/drafts/one-stop-activity-page.md` and left out of draft PR #3; Claude's review
(`docs/reports/drafts-review-15-dec.md`, on branch `claude/project-thread-33yhrg`) checked each one against v1 and the
stored data. **You build, Claude reviews.** Nothing here goes live until Claude has reviewed it and JP has said merge.

## Step 0: handover first (rules 7 and 11 of the project)
Before any building, read these and open your first message with the list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file (on `claude/project-thread-qpuq3f`).
2. `docs/HANDOFF.md` and `docs/TRACKER.md` (both on `claude/project-thread-qro3b7`; there is no TRACKER on the live branch yet).
3. `docs/drafts/one-stop-activity-page.md` (live branch `claude/project-thread-rtr81y`): the agreed draft.
4. `docs/reports/drafts-review-15-dec.md` (branch `claude/project-thread-33yhrg`): the review, section 1.
5. `docs/reports/activity-page.md` (branch `claude/project-thread-qro3b7`): what PR #3 built and what it left out.
6. Every file the above name that you need. Read PR #3's code before touching it: `cyclotron/web/_activity.py`,
   `_ride_chart.py`, `_ride_tables.py`, `templates/activity.html`, `_ride_view.html`, `static/ride.js`.
7. v1 (`JRyds/cyclotron`, `origin/main`): `app/templates/activity_page.html`, `app/static/activity.js`,
   `app/sport_display.py`. Check these through `gh api` or the sibling repo if it is on disk.
Do not build until the list matches this task. If anything in the draft or review conflicts with the code, **stop and
report it to JP**; do not work around it.

## Branch
PR #3 is draft, open, head `claude/project-thread-qro3b7` (Claude's Activity page build, not live). Create
**`gemini/activity-page-extras` from `origin/claude/project-thread-qro3b7`**. Never push code to a `claude/*` branch.
Open a draft pull request into `claude/project-thread-qro3b7`, not into the live branch. When PR #4 (the PR checklist)
is merged into the base, the PR description must follow `.github/pull_request_template.md`; until then include the same
sections by hand: files read, checks, layout taken from v1, visible changes agreed by JP, tracker updated, at most 4
"only JP can judge" items.

## The seven items (JP agreed; do not narrow, drop or add)
Page layout and style come from v1's `activity_page.html` and `style.css`, adapted for v2 (rule 11). Every number comes
from stored data (`analysis_bundles`, `activities_*`, `athletes`); if something is not stored, show blank, never invent.

**(a) Watts-per-kg switch.** v1 has it (`activity_page.html:20`, `activity.js` `.sw` pattern). Add the `W | W/kg` Power
unit switch on the Activity page so the headline, Stats and Laps power figures and the chart follow it (the draft, section 3, lists these).
Weight is the dated weight in force on the ride day (`athletes.values_on`, as `_ride_tables.py` already does for the
power curve). Before the first Garmin weigh-in, the W/kg option shows "No weight from Garmin" (D2 section 1, `docs/d2/sports-science-reference.md:18`, JP 10 Dec; `docs/d3/traceability.md:19`; Home already uses this text, `home.html:56`). Do not hide the switch and never guess a weight. (The wording is in D2, not in `docs/d4/screens.md`, which only says weight comes from Garmin.)

**(b) Chart and route coloured by power zone.** v1 has it (`activity.js` ~157-260, `activity_page.html:47,69`). Add the
`Zones` option to the chart Power and Heart rate unit switches: lines coloured by the zone each sample falls in, and the
route line likewise, with v1's `.map-legend` zone bar. Zone limits are the FTP and max HR used on that ride day
(`analysis_bundles.used`), as the Zones tab already uses.

**(c) Strength tab showing sets.** v1 has it (`activity_page.html:141`). For strength activities add a `Sets` tab from
`activities_parts.sets_json` (stored): Set, Exercise, Time, Reps, Weight, plus a per-exercise summary. Leave out volume
and rest per set (JP kept those out, draft section 1 item 4).

**(d) Left/right pedal balance.** v1 has it (`sport_display.py:176`). Show `L/R Balance` in the Power block of Stats when
the ride recorded it. The decoder exists (`dataprofile/_rides.py:9`); the value is a session field. Blank when not
recorded.

**(e) Calendar back link.** When the page is opened from the Calendar, the back link reads `← Calendar`; otherwise `← Activities`. (v1 had only `← Activities`; this is in the agreed draft, section 2 item 5.)

**(f) kJ/kg in Efforts and temperature on Z2 blocks.** PR #3 left both out saying they were not stored; the review found
they are. kJ/kg: `kj_before` per effort (`analysis/_efforts.py:74`) divided by the dated weight; blank when no weigh-in (the review's wording; D2 section 1 only names durability kJ/kg for the "No weight from Garmin" text, so use blank here).
Add it as the `kJ/kg before` column the draft lists (section 4 item 13) and keep PR #3's "Work before (kJ)" column; do not remove a figure PR #3 shows. If the table gets too wide, report it to JP instead of cutting a column. Temperature: `steady_blocks`
store `temperature_c` for the same blocks (`analysis/_cycling.py:96-101`); show `Temp °C` on Steady Z2 blocks.
Confirm both in the code first; if either is not actually stored, stop and report.

**(g) Power, % FTP and heart rate columns on each climb.** The bundle's climbs hold only length, gain and grade
(`analysis/_efforts.py:22-38`). This needs a **small change in `analysis`**: compute average power and average HR over
each climb's span from the streams, and store them in the climb record; % FTP uses the FTP used that day. Keep it in
proportion: one small function with a test, and stored rides re-run so old climbs get the new columns (the review says "plus re-run of stored rides"). How bundles are re-run today, and whether a version bump is needed, is unknown to Claude: read the code and say what you found in your report. Blank for a climb where no power or HR was recorded. Do not touch climb detection or the
flat-end trimming (Gemini's separate unchecked item).

## Rules that apply (project rules 7 to 14)
- Build only what is above. Anything else you think is missing: list it for JP with a recommendation, do not build it.
- No invented numbers, thresholds or names. Every label and figure checked against the draft, stored data and code;
  sourced or removed. Unknown means say unknown.
- Modular design stays as in `docs/d3/technical-design.md`: one small `api.py` per module, import-linter contracts kept,
  files at most 300 lines (150 for `api.py`), tables owned by their module. No new tables. The only change outside `web`
  is item (g) in `analysis`, through its `api.py`.
- Never apply a suggestion that drops or narrows a feature; list it for JP.
- Checks before handover, from the repo root: `ruff format .`, `ruff check .`, `lint-imports`, `pytest -q`. A test for
  every item, including the blank cases (no weight, no L/R, no power on a climb).
- Click through every changed page yourself at a laptop-sized and a phone-sized window (rules.md item 16): a cycling ride
  with power, an indoor ride, a strength activity, a ride opened from the Calendar. No console errors.
- Do not touch the live app or the live branch with code. Test copy on JP's laptop only, with its own data folder.

## Handover
1. Report to `docs/reports/activity-page-extras.md`: files read, each item done or not with where, commits, checks and
   results, what differs from the draft, what you could not check.
2. Update `docs/TRACKER.md` on your branch (draft, report and branch, each with its state).
3. Push the branch and open the draft PR. Do not merge anything.
4. Tell JP in at most 4 numbered items only what he alone can judge (his real rides, a real strength activity, how the
   zone colours look), each with one line on why. Claude reviews your result before anything goes live.
