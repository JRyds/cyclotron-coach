# Build report: Onboarding screens — Slice 1b (`gemini/onboarding-screens`, v2.5.0)

## What was built
1. **Step 1 (`/setup`) method choices (`cyclotron/web/_setup.py`, `cyclotron/web/templates/setup.html`):**
   - Replaced free-text FTP and max HR "how do you know?" fields with locked choice lists (`athletes.FTP_METHODS` and `athletes.MAX_HR_METHODS`), required when FTP is entered / always required for max HR, with 1–60 char name check and Step 1 of 8 progress bar.
2. **8-step Onboarding wizard (`cyclotron/web/_profile.py`, `_profile_v2.py`, `_profile_labels.py`, `templates/onboarding/`):**
   - Steps 2–7 (`Your week`, `Other regular sessions`, `Days away`, `Goals`, `Current injuries`, `How the coach works with you`) with progressive-enhancement JS (`static/onboarding.js`) for dynamic rows, caps, conditional fields (ERG, trainer Other, leg fatigue, Multi-day days, Maintenance mode, Yes/No injuries, live 500-char notes counter).
   - Step 8 (`Check and save`) read-only summary with **Change** links back to each step; answers stay in the session draft until **Save and go to Home**, which writes the v2 profile, updates `intensity_mix`, syncs future away ranges to training breaks, and supersedes old open cards.
3. **Settings > What the coach knows (`templates/settings/profile.html`, `_sections.py`):**
   - Auto-migrates v1 profiles to v2 on view (non-destructive) and displays plain-English migration notices if notes exceed 500 chars or migrated riding days need time caps.
   - Renders Steps 2–7 as 6 separate cards with individual Save buttons; unchanged saves leave `profile_start` untouched, while real edits move `profile_start` and supersede old open cards.
   - Adds red **Start again** button at the bottom linking to the dedicated confirmation screen.
4. **Start again confirmation screen (`templates/start_again.html`, `/settings/start-again`):**
   - Dedicated page (not a pop-up) with the agreed plain-English warning, `Type START to confirm` guard (both client-side button enable and server-side check), running `coach.start_again()` and redirecting to Step 2 while keeping Step 1 untouched.
5. **Old-notes / old-chat cutoff banner (`templates/coach.html`, `templates/activity.html`, `_activity.py`):**
   - Threads with `before_profile_start` stay readable with the banner *"Written before your profile changed on \<date\>. The coach doesn't see this conversation any more."* and replace the reply box with *"Start a new conversation"* (Coach chat) or *"Get coaching again"* (ride).
6. **v2 goals compatibility (`_calendar_plan.py`, `_history.py`, `_progress.py`):**
   - Calendar goal markers, History target lines, and Progress goal cards read `goals_v2` alongside v1 `goals`.

## Checks run
- `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q` (all tests green, including file-size ≤ 300 lines and version match `2.5.0`).
- Built-in browser click-through at laptop (`1280×800`) and phone (`390×844`) widths on a local test copy (temp `CYCLOTRON_DATA_DIR`, Garmin/sync stubbed): all 8 steps, Back/Next/Change, Settings section saves (no-op + real edit), Start again (`start` vs `START` -> Step 2), zero horizontal overflow.
- Independent read-only Gemini review pass.

## Open / next
- Next in Option B sequence: Slice 2 — Modular coaching knowledge loader (`cyclotron/coach/knowledge/`).
