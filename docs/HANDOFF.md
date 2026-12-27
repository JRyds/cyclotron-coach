# Handoff: CycloTron Coach (Gemini)

Updated 27 Dec 2026 (live at v2.7.0).
Every build or doc thread reads this file and `docs/TRACKER.md` before starting, and keeps both current with every PR.

## 1. Roles and workflow
- **JP (owner):** sets priorities; gives an explicit "yes" to a short "what I will do" summary before any code or doc change; approves visible changes and scope cuts; says "merge" in chat after CI is green; backs up `/DATA/AppData/cyclotron-coach` and updates the ZimaOS container.
- **Gemini (builder and project manager):** proposes designs, pushes back on flaws or scope jumps, finishes one slice before opening the next, builds on `gemini/<task>` branches, runs local checks and click-through tests (using the built-in browser), runs an independent read-only Gemini review pass before opening a PR via `gh`, merges via `gh` only after JP says "merge" in chat, and confirms both CI and the post-merge Docker image build are green.
- **Working rules:** JP's working rules and product decisions are recorded in `docs/handover/switch-plan.md` (§4 and §5), with these updates for the switch:
  - Gemini has direct repo access (no separate manager/worker chat split).
  - Independent review is done by a fresh, read-only Gemini session (separate context from the builder) plus CI and `tools/pr_check.py`. JP checks only the 1–4 "Only JP can judge" items, explained in plain English in chat.
  - `gh` is used to open PRs, monitor CI and post-merge image builds, and merge PRs once JP gives an explicit "merge" in chat.
  - Keep written drafts and JP sign-off for multi-step features; skip separate `docs/gemini/task-*.md` files for small fixes (a short "what I will do" summary and JP's "yes" is enough).

## 2. Milestones (JP, 11 Dec)
1. **Calendar as a diary.** Built (live from v2.0.5).
2. **Planned sessions.** Built (live from v2.1.0 / v2.1.1).
3. **The coach writes and edits the plan** through Accept/Decline cards. Built in 6 slices + fixes (`v2.2.2`–`v2.4.1`); real "Plan ahead" verification on JP's data still required after plan changes.
4. **Push to the Edge directly via `python-garminconnect` (not Intervals.icu).** Waiting.
5. **Flags, FTP and test suggestions, weekly summary.** Waiting.

## 3. Branches, commits and releases
`claude/project-thread-rtr81y` is the **live branch**: every merge into it builds `ghcr.io/jryds/cyclotron-coach:preview`, which JP runs at `http://192.168.1.30:8743/`.
1. Start every task on a new `gemini/<task>` branch from `origin/claude/project-thread-rtr81y`. Bring in later live changes with `git merge origin/claude/project-thread-rtr81y`; never rebase or force-push a pushed branch.
2. One change per commit with a clear message ending in `Co-Authored-By: Gemini <noreply@google.com>`.
3. For code releases, bump the version in `pyproject.toml` and `cyclotron/platform/api.py` together (CI fails if they differ).
4. End each build task with a short report in `docs/reports/<task>.md` (what was done, checks run, anything open).
5. Before opening a PR, all local checks must pass: `ruff format --check .`, `ruff check .`, `lint-imports` (6/6 contracts kept), `pytest -q`, desktop and phone click-through for any web change, and a fresh read-only review pass.
6. Every PR uses the full `.github/pull_request_template.md` enforced by `tools/pr_check.py` (including `docs/TRACKER.md` update for code/workflow changes and 1–4 "Only JP can judge" items with reasons).
7. Never tell JP to merge until CI and `pr_check.py` are green. After JP merges, wait for the **post-merge image build to be green** and report it—a merge is not finished before that.
8. Read-only browser inspection of the live server (`http://192.168.1.30:8743/` or via a local read-only forwarder) is allowed when JP asks or to inspect live pages/event logs. Never write live data or trigger paid AI calls on the live server without JP's explicit go-ahead; run local test copies against an empty temp `CYCLOTRON_DATA_DIR`.
9. Ask JP before any real "Plan ahead" AI call (costs roughly $0.30).

## 4. Current state and agreed order of work (27 Dec 2026)
- **Live:** `claude/project-thread-rtr81y`, version **2.7.0** (PR #57 merged, `936a5f4`: Slice 5 discipline modules `race`/`brevet`/`multi_day`, ongoing-constraint `coach_profile` updates, and button-choice planning question replies).
- **In PR:** `gemini/hr-zones-seiler` (v2.7.1: replace Garmin 50–90% HR zone defaults with Olympiatoppen / Seiler 2010 5-zone % max HR cutoffs `55/72/82/87/92%` and cycling names, bump `PROCESSING_VERSION` to 8).
- **Agreed sequence (Option B):**
  1. **Handover cleanup** (`gemini/handover-cleanup`, docs only) — update `docs/HANDOFF.md` and `docs/TRACKER.md` for Gemini ownership and current live state.
  2. **Modular coaching architecture (design first, no code):** Design discrete, trigger-loaded coaching modules from first principles so only relevant coaching knowledge loads per discipline, goal, and call type. Treat all four unapproved drafts (`docs/handover/coach-knowledge/*` and `docs/handover/coach-knowledge-split-17-dec.md`) as untrusted reference notes, not a base; verify every cycling rule against real cycling sources and never invent numbers.
  3. **Onboarding redo build:** Align PR #43 fields with the coaching module input contract, then build the 8-step onboarding and real Start again.
  4. **Coaching modules build:** Build in discrete vertical slices (starting with core + planning principles + one discipline), verified with a real "Plan ahead" check.
  5. **Later:** Strength sessions as Calendar notes; VO2 rep watts vs FTP; empty "Plan ahead" threads in Conversations; Milestone 4 (direct Garmin Connect workout push via `python-garminconnect`, not Intervals.icu); Milestone 5 (Flags, FTP/test suggestions, weekly summary).

## 5. Architecture guardrails
- Strict downward layers and `api.py`-only imports enforced by `.importlinter` (reserved layers: `dispatch`, `flags`, `suggestions`).
- Tables are `<module>_<name>`, STRICT, with `athlete_id`; migrations live inside the owning module.
- Python files, templates, tests and tools stay at or under 300 lines (150 for `api.py`), enforced by `tests/test_file_sizes.py`.
- Layout and styles follow v2's stylesheet and existing pages; check v1 only when comparing v1 behaviour.
- Never commit API keys, passwords, or JP's personal data.

## 6. Recent handoffs (last 5)
- 27 Dec, Gemini: Sports-science % Max HR zones (`gemini/hr-zones-seiler`, v2.7.1) — replaced Garmin 50–90% HR defaults with Olympiatoppen / Seiler (2010) `55/72/82/87/92%` cutoffs and `Recovery`/`Endurance`/`Tempo`/`Threshold`/`VO2 Max` names, bumped `PROCESSING_VERSION` to 8, updated D2 §3 and tests, noted M4 uses `python-garminconnect`.
- 18 Dec, Gemini: Slice 5 + ongoing-constraint `coach_profile` + button-choice question replies (`gemini/slice5-and-chat-ux`, v2.7.0) merged into `claude/project-thread-rtr81y` (PR #57, `936a5f4`).
- 18 Dec, Gemini: Visual roadmap grid + Fri–Sun planning window (`gemini/roadmap-grid-and-window`, v2.6.4) merged into `claude/project-thread-rtr81y` (PR #56, `d0410cb`).
- 18 Dec, Gemini: Plan & Roadmap UX polish (`gemini/plan-ux-polish`, v2.6.3) merged into `claude/project-thread-rtr81y` (PR #55, `d9615a3`).
- 18 Dec, Gemini: Plan archetype pipeline fix (`gemini/plan-archetype-pipeline`, v2.6.2) merged into `claude/project-thread-rtr81y` (PR #54, `d6760cf`).
