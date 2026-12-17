# Switch plan: development moves from Claude to Gemini (PROPOSAL, 17 Dec 2026)

**To Gemini.** JP is switching all development of CycloTron Coach to you (Antigravity). Claude has stopped. This is a proposal. **Reply with your opinion first and build nothing** until JP answers. Say what you would change, and which files you read.

## 1. What is live
- Version **2.4.1** on JP's ZimaOS server (http://192.168.1.30:8743/), image `ghcr.io/jryds/cyclotron-coach:preview`, built by CI from branch `claude/project-thread-rtr81y`.
- That branch is the live branch. Every merge into it builds a new `:preview` image.
- PR 43 (onboarding mock-up, docs only, branch `gemini/onboarding-mockup`) is open; JP approved the mock-up.

## 2. How a release goes
1. Branch from `claude/project-thread-rtr81y`, build, commit.
2. Open a PR into it with the full template (`.github/pull_request_template.md`). `tools/pr_check.py` enforces it.
3. CI and `pr_check.py` green (ruff, lint-imports, pytest).
4. Merge. Wait for the **post-merge image build to be green** and report it. A merge is not finished before that.
5. JP copies `/DATA/AppData/cyclotron-coach` as a backup, then updates the container on the server.
Bump the version in `pyproject.toml` and `cyclotron/platform/api.py` together (a test fails if they differ).

## 3. Open work, in order
1. **Onboarding mock-up (PR 43):** JP reviews, then merge the docs.
2. **Decisions already taken for onboarding:** keep the event type field; distance 1 to 10,000 km; multi-day tour has a required "Number of days" field; time trial removed from event types.
3. **Onboarding build with a real Start again** (task file to write from `docs/drafts/onboarding.md` and `docs/handover/onboarding-draft-17-dec.md`). JP's six yes decisions: drop unused sections; old-notes cutoff at profile save; notes box 500 characters; Start again removes future coach-planned sessions; up to 3 goals with one main; PR 40 closed.
4. **Coaching knowledge split** into trigger-loaded modules, with rules enforced in code and CI, not prose. Draft: `coach-knowledge/coaching-modules-spec.md`. **Not approved by JP**; he rejected how it was produced. Three progression items are unresolved (weekly time, long-ride growth, long-ride length). Rework with JP before any build.
5. **Later:** the 4 x 8 min VO2 session; strength sessions as Calendar notes; VO2 rep watts versus FTP; empty "Plan ahead" threads still listed in Conversations.
6. **Still to check:** a real Plan ahead call on JP's data after each plan change. Ask JP first; a call costs roughly $0.30.

## 4. JP's working rules (copied word for word from the project instructions)
1. Manager chat has no repo access. Never answer code, UI, draft, or test questions from memory and never say work is "probably fine" unchecked. You may dispatch a fresh read-only worker thread (one per day/milestone) to check the repo without asking, and report what it found.
2. Explicit yes before any change. Never start or restart a build/edit thread without JP's explicit "yes" to a short "what I will do" summary. A "yes" to another question is not a go.
3. Stop means stop. When JP says stop or points out a mistake: halt, state a short numbered plan, and wait for his explicit yes.
4. Who builds & models. Gemini builds from a repo task file; Claude reviews and verifies. Use a Claude build thread only if Gemini is out of credit and JP approves. Default to Sonnet; use Opus only for reviewing PRs/drafts, and say "switch back to Sonnet" in the same reply when review ends.
5. Research & sourcing. Source every claim (v1 code, Garmin docs, sports science). Never invent numbers, thresholds, or names; if unknown, say so once.
6. Drafts & scope. Send whole drafts, not drip-fed questions; answer doc comments in one numbered list. Build what was agreed—never re-plan it. Any visible change, scope cut, or reviewer suggestion that narrows a feature is a proposal with a recommendation; wait for JP's yes. Push back when JP's idea has a flaw, and never contradict an earlier instruction without saying so.
7. Layout & proportion. Page layout and style come from v2's own stylesheet and existing v2 pages, never designed from scratch; v1 is checked only when a question is about how v1 behaved. Keep checks proportionate to a home app for two people.
8. Handover & PR gate. Every build thread reads docs/HANDOFF.md, docs/TRACKER.md, and every file they name before building, and completes the full PR template (including desktop/phone click-through, docs/TRACKER.md update, 1-4 "Only JP can judge" items with why, and a "click this, expect that" test checklist from the code). Never tell JP to merge until CI and the PR checklist are green.
9. Communication. Plain descriptive English—no jargon, shorthand, or apology openers (state real cause + fix). Every message stands alone (no "see above"), stays short, asks clear yes/no questions that state what "yes" does, and ends with Next:.
10. Hard rules live in CI, not Memory. Do not save new workflow rules to Project Memory—put automatable rules into tools/pr_check.py / CI instead.

Note: rule 4 says Claude reviews. With the switch, who reviews is part of what you should comment on (section 6).

## 5. JP's product decisions (from project memory)
- A cycling coaching app, not a Garmin Connect replacement. Opened after rides: how the ride affects the plan, when the plan changes, successes, regressions. Sofia's needs equal JP's.
- No app-side spending cap; other sports count in load only; coaching by button, no polling timer; zones as % of FTP and max HR with a copy-to-Garmin prompt; RPE and feel from the FIT file; CP testing kept (feeds durability); no Body Battery or Sleep Score.
- FTP and max HR are entered at onboarding; after that the coach suggests a test or new value by a recognised method. Garmin's estimates are never used.
- Technical choices are for the builder; do not ask JP about them. Ask him only yes/no questions about what he sees or what a feature does.
- JP wants Claude/Gemini to run the click-through tests themselves, not hand him lists.
- Hard-ride count is our own rule (an effort of 60 s or more above 105% FTP, or 60 s above the HR band without power); only about 2 hard sessions a week is published (Stoggl and Sperlich 2015).
- No step under 3 minutes in non-ERG workouts, ever. The coach decides rather than handing choices back, and never talks about sources or figure names.
- Weight is required on /setup. Goals live only in the coach profile.
- Never raise break weeks.
- Test data until JP re-onboards for real.

## 6. How Claude proposes the switch is handled
1. **You reply first** with your opinion of this plan and any changes, plus the files you read. No code.
2. **JP decides** which changes stand. Nothing starts without his yes (rule 2).
3. **You build from task files**, one slice at a time on `gemini/<task>` branches, each with a report in `docs/reports/`, as in `docs/HANDOFF.md`.
4. **Review:** Claude can no longer be assumed available. Propose who checks your work: for example a fresh Gemini session that did not write the code, plus CI and `tools/pr_check.py`, with JP clicking through only the "Only JP can judge" items.
5. **Merging:** your machine has no `gh`. Either JP merges on the GitHub website after CI is green, or he installs `gh`. Say which you prefer.
6. **Keep docs/TRACKER.md and docs/HANDOFF.md current** with every PR.

## 7. Learned the hard way
- Docker Hub rate limits blocked the 2.3.0 and 2.3.1 image builds once. A re-run fixed it. Always wait for the post-merge image build and confirm it is green.
- Auto mode on Claude's side blocked merges without JP's own words attached. Expect a human yes for merges.
- The first real plan call failed twice because `house.md` never defined `<workout>`; a real call on JP's data found 30 problems the tests missed. Tests alone do not prove the coach works.
- First sync after a processing-version bump re-processes all rides and is slow.
- Static files use content-hash URLs; if JP sees old behaviour, hard reload first.
- Keep every message to JP very short. He has little patience for long messages or many questions.
