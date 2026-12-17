# Review: PR #28, M3 slice 2 (v2.2.3), 16 Dec 2026

Reviewer: Claude (Opus), read-only. Branch `gemini/m3-slice2` at 2ac7c07, into `claude/project-thread-rtr81y`.
Checked against `docs/gemini/task-m3-slice2.md` and `docs/drafts/m3-coach-month.md` section 11 (JP's Q1-Q4 yes).

## Verdict: sound, merge

## What I ran myself
- `ruff check .`, `ruff format --check .`: clean (307 files). `lint-imports`: 6 kept, 0 broken. `pytest -q`: 390 passed.
- Migration on an old-format database (my own script, not Gemini's test): built a database with the base branch's
  code (coach step 1 only), filled it with 12 threads of every old kind for two athletes, 24 messages and 12 actions
  (every kind x open/accepted/declined), then ran the new code's migration runner.
  - Only coach step 2 ran; a checked backup `pre-migration-2026-12-16.db` was written first.
  - Every row of coach_threads, coach_messages, coach_actions, coach_packages, coach_calls is byte-for-byte identical
    before and after (same ids). `foreign_key_check` empty, `integrity_check` ok.
  - New table definitions carry `plan` and `superseded`; both indexes on coach_threads and the one on coach_actions are back.
  - After: a `plan` thread, message and `superseded` plan action insert fine; a second activity thread for the same
    activity is refused (unique index), an action pointing at a missing message is refused (foreign key), an unknown
    status is refused.
  - The old code then refuses the migrated database ("steps this CycloTron doesn't know"), as the runner promises.
- Foreign keys: the runner (`platform/_migrations.apply`) already turns foreign keys off for each step and runs
  `foreign_key_check` before commit, so the drop-and-rebuild is safe without `defer_foreign_keys`. Gemini reported the same.
- Read the whole diff: `_store` (decide refuses unknown statuses, only closes open cards; `supersede_open` and
  `open_actions` scoped by athlete and kind; messages carry their actions), `_package.conversation` (a `card`
  key only on coach messages that have a card; plain messages unchanged; third, uncached block only),
  `_schema.ACTION_KINDS` + `PLAN_ON = False` in `_checks` (a plan card is refused and the reply retried, so no plan card
  can reach anyone yet), `EFFORTS["plan"] = "high"` with D3 7.3 updated.
- Planning sections of `methods.md` and `docs/d2/coaching-methods.md` are identical. No sources, links or study
  names in the sent text; no "hard" for the top band in the new lines.
- Word counts: house.md 587 -> 630 (+43, cap 90). methods.md 3514 -> 3616 (+102). Both within the task's budget.
- Largest coach files: `_package.py` 210, `_store.py` 196 lines (cap 300).
- CI on 2ac7c07: `checks` success, `rules` success. PR template complete.

## Taken from Gemini's report, not redone
- The live app start (`/calendar`, `/coach` 200, `/settings` shows 2.2.3). No page changed in this slice.

## Small things for later (not blocking)
1. `docs/d2/sports-science-reference.md`, row "Strength days", still says "next to hard rides" (reference doc only,
   not sent to the coach). Tidy it with the next coach-text change.
2. The report and the test give the methods.md baseline as 3515 words; it is 3514. Harmless (test is one word looser).
3. The PR ticks "Clicked through every changed page"; no page changed, so it should read "none".

## Only JP can judge (wording sent with every coach call)
1. Q2: "With no dated goal, alternate base and build: after a stretch of build go back to base, and move to build when
   decoupling on long steady rides stays under 5%. No published rule gives block lengths; say so."
2. Q3: "Suggest a test only when the signs say so (for example the app's own flags), never on a timer."
3. Q4: "A missed session with Above threshold work is dropped, not squeezed in next to another; name a pattern of
   misses and ask what is behind it. This is our way of working, not a published rule; say so."
4. house.md: "Each card's status (open, accepted, declined, superseded) is shown on its message in conversation. Do not
   offer a declined card again unchanged." and "One at a time (at most one open plan card)."
