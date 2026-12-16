# Task: Milestone 3, slice 5 — switch it on: the coach writes plan cards

Name for this task: **m3-slice5**. Written by Claude on 16 Dec 2026. **You build, Claude reviews.** Nothing goes live
until Claude has reviewed it, CI and the PR checklist are green, and the PR is merged.

**Build order: slice 4 must be merged into `claude/project-thread-rtr81y` first** (check `docs/HANDOFF.md` section 5:
item 11 ticked, and `git log origin/claude/project-thread-rtr81y` shows it). If it is not, stop and tell JP.

This is **slice 5 of 6** in section 9 of `docs/drafts/m3-coach-month.md` (the source of truth; read it whole). JP said
yes on 16 Dec to the whole of Milestone 3 and answered its four questions (Q1 to Q4: yes). Build exactly what is below.
Do not add, narrow or drop anything. Anything else you think is missing: list it for JP with a recommendation, do not
build it (rules.md items 8 and 10). Slice 1's task file (`docs/gemini/task-m3-slice1.md`) is the model for tone and
detail.

**What this slice is, in plain words:** for the first time the coach can write a plan card: in Coach chat when the rider asks ("plan next week", "I'm ill"), and as one small card under a ride note at input level suggestions. This is the slice that spends tokens (only when the rider presses a button). About $0.20 for a plan call (draft section 8).

## Step 0: handover first
Before any building, open your first message with this list, one line each on what the file says:
1. `docs/gemini/rules.md` and this file.
2. `docs/HANDOFF.md` (section 5 queue item 12 points here) and `docs/TRACKER.md`.
3. `docs/drafts/m3-coach-month.md` (all of it) and the reports of the earlier M3 slices in `docs/reports/`.
4. Slices 1 to 4 reports and code (`calendar.accept/preview`, `coach/_plan.py`, `_plan_checks.py`, `plan_part`, `PLAN_ON`, `store_plan_card`, the card in `web`).
5. `cyclotron/coach/_flow.py` (`start`, `answer`, `reply`, `_save_note`, `ask`), `_chat.py` (`chat`, `_talk`), `_package.py` (`activity_package`, `general_package`, `system`), `_client.py` (`call`, `EFFORTS`, `plan_capable`), `_checks.py` (`note`, `reply`, `action`), `_schema.py`, `house.md`, `methods.md`.
6. `docs/d3/technical-design.md` sections 7.1, 7.2, 7.3, 12 (cost), `cyclotron/web/_coach_chat.py`, `cyclotron/coach/_view.py`, `cyclotron/web/_plan_card.py` and `cyclotron/web/templates/_plan_card.html`.
7. `.importlinter`, `tests/test_version.py`, `.github/pull_request_template.md` and `tools/pr_check.py` (the PR check fails a PR that skips a section).
Send me the list of files you read. If anything here conflicts with the code or the draft, **stop and report it to JP**;
do not work around it.

## Branch
Create **`gemini/m3-slice5` from `origin/claude/project-thread-rtr81y`** (latest, version 2.2.5). Never push code to a
`claude/*` branch. Open a **draft** pull request into `claude/project-thread-rtr81y`. Do not merge. One change per commit.

## What to build

### A. Plan cards from Coach chat
- `chat(athlete_id, text, thread_id=None, kind="general")`: when a plan part is allowed (below) the package is `general_package` plus `plan_part` **attached under the key `"plan"`** (`house.md` and the plan check read `plan.rides` and `plan.window`; under any other key the check finds no rides and refuses every ride-based week; add a test that reads `package["plan"]["rides"]`; same key in section B); the call kind sent to `_client.call` is `plan` (effort `high`, reply allowance `PLAN_REPLY_TOKENS`) for threads of kind `plan`, and `chat` as today for `general` threads. The reply may carry a `plan` action; `_checks.action` now accepts it (`PLAN_ON = True`) and runs the slice 3 plan checks with the real package and `today`. A valid card is stored with `store_plan_card` (older open plan cards superseded). A refused card is retried once with the reasons (existing `ask`).
- **When the plan part is sent (draft section 6.3):** at input level `suggestions` and in threads of kind `plan`. At the other levels a `general` chat gets no plan part and so cannot write a plan; report this in the report under "decisions for JP" with a recommendation (it is draft-faithful, but a rider at a lower level who types "plan next week" gets a plain reply, not a card; the Plan ahead button of slice 6 is their way in).

### B. A small plan card after a ride, at suggestions level
In `_flow.start/answer` (the note call) at input level `suggestions` only: the package gets `plan_part` under the key `"plan"`, the reply allowance is `PLAN_REPLY_TOKENS`, and the note's existing `action` may be a `plan` card when the ride warrants it ("when the ride warrants it" is the coach's judgement; the card must pass the same checks). No extra call. At other levels the note call is exactly as before (byte-identical package; add a test).

### C. Coach text for plans (the last pieces)
`house.md` / `methods.md`: only what is still missing after slice 3 and only if you find a gap; at most 60 words total; same rules as slice 2 (no sources, "Above threshold", identical D2 text). Say in the report what you added or that nothing was needed.

### D. Cost and checks
- Cut-off replies: the slice 3 message "ask for one week" is what the rider sees.
- `coach_calls` records the `plan` kind with tokens (existing). No new table.
- Add a short line to `docs/d3/technical-design.md` section 12 with the measured token counts from the fake client's `usage` for a plan call, labelled "fake-client estimate, real figures come from `coach_calls` on JP's server".

### E. Two small fixes from Claude's review of slice 4 (`reviews/m3-slice4-review-16-dec.md`)
1. **A stale plan card must offer Decline.** Today, when the Calendar changed after the coach proposed a plan, the open card shows the notice "Your calendar changed since the coach wrote this. Ask the coach again." and no buttons, so the plan box stays above the Calendar until the coach sends a newer plan. Fix, in plain words: a stale open card keeps its notice, shows **no Accept**, and shows a **Decline** button; pressing it closes the card as declined and the box goes away. In code: in `cyclotron/web/_plan_card.py` (`enrich_card`, the `if is_stale:` branch) set `show_decline = True` there; the template `_plan_card.html` already draws the button. Check that the existing Decline path (`/cards/<id>` with `accept=0`, `_chat.py` `decide`) closes a stale card without touching the Calendar.
2. **Dated test card: catch `calendar.Stale` too.** In `cyclotron/coach/_chat.py` `_apply` (the `kind == "test"` branch with a date and workout) only `calendar.Refused` is caught; `calendar.Stale` would show an error page. This is rare (the base is read at Accept time) but fix it the same way as `_apply_plan`: catch `calendar.Stale`, close the card as `superseded`, log it, and raise `CoachError` with the stale message, so the rider sees the same plain message as for a plan card.

## Tests (fake client)
1. Chat at suggestions level: "plan next week" returns a valid plan card; stored as a `plan` action with `base_change_id`; the calendar is untouched until Accept; the call kind is `plan` in a `plan` thread and `chat` in a general thread.
2. A card with a bad workout, a week without basis, or a stale session id is retried once with the reasons; two failures save nothing (existing refusal message).
3. A second plan card supersedes the first open one; a declined card is visible to the coach as `declined` in the next call.
4. After a ride at suggestions level the note may carry a plan card; at the other levels the package sent is identical to before this slice (compare the sent text).
5. Plan part and 6000-token allowance only at suggestions level and in `plan` threads.
6. The accepted card appears on the Calendar after Accept (end to end with the fake client and slice 4's page: chat, card, Accept, sessions present).
7. `coach_calls` has a `plan` row with tokens.
8. (E1) Open plan card, then change the Calendar (add or remove a session) so the card is stale: the page shows the stale notice, **no Accept button and a Decline button**; posting Decline gives status `declined`, the Calendar band is gone and the Calendar itself is unchanged. A fresh (not stale) card still shows both buttons.
9. (E2) Dated test card whose Accept raises `calendar.Stale` (force it by patching `calendar.accept` or changing `latest_change_id`): the rider gets the plain stale message (no error page), the card is `superseded`, nothing is scheduled.

## Checks, counts and limits
- From the repo root: `ruff format .`, `ruff check .`, `lint-imports` (6 contracts kept, 0 broken), `pytest -q`. Put the real outputs in the report.
- Size: 300 lines per file (150 for `api.py`); the size test covers tests, templates and markdown. Report any file above 280.
- **Version:** bump the patch/minor version in both `pyproject.toml` and `cyclotron/platform/api.py` from `2.2.5` to **`2.3.0`**; `tests/test_version.py` fails if they differ.
- **Pages:** slice 4 built the card; here only the Coach chat reply may now contain one. Click through Coach chat with the fake client's seeded card at phone and laptop width and say what you saw. Run the app once; `/calendar` and `/coach` open.
- No key is used and no real coach call is made by you; every coach test uses the fake client of `cyclotron/coach/tests/test_coach.py`. Say so in the report.
- Commit messages end with `Co-Authored-By: Gemini <noreply@google.com>` (rules.md item 17).

## Later, not in this task (do not build)
Slice 6 (the Plan ahead button on the Calendar). Plan cards in Coach chat and after rides are the whole of this slice.

## Handover
1. Report to `docs/reports/m3-slice5.md`: files read, what was built with files and lines, tests added, commits, the real check outputs, differences from this file, what you could not check.
2. Update `docs/TRACKER.md` on your branch (report and branch rows; the M3 draft row says which slices are built); tick queue item 12 in `docs/HANDOFF.md` section 5 and add a line to section 7.
3. Push the branch and open the **draft** PR into `claude/project-thread-rtr81y` using the full `.github/pull_request_template.md`: every heading, one line per handover file read (HANDOFF.md and TRACKER.md must both appear), numbered "click this, expect that" steps written from your code, all six checks ticked only if true, and 1 to 4 "Only JP can judge" items each with "Why only JP". Wait for CI and the "PR rules" check to be green. Do not merge and do not tell JP to merge until both are green.
4. Tell JP in at most 4 numbered items only what he alone can judge, each with one line on why. Likely: (1) the first real plan the coach writes for JP's own week: is it tied to a real ride and figure, are the sessions sensible; (2) the cost on his server after a week (read from `coach_calls`); (3) tone of the plan card's wording; (4) whether the lower-input-level limit (no plan part in a general chat) is fine. Why only JP: needs his real rides, real coach and real Anthropic bill.

## The one line JP pastes into Antigravity
> Read `docs/gemini/task-m3-slice5.md` on branch `claude/project-thread-rtr81y` in JRyds/cyclotron-coach, then do Step 0 (send me the list of files you read) before you build anything.
