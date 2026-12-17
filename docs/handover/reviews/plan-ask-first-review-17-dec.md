# Review: PR #41 plan-ask-first (v2.4.1), 17 Dec 2026 (Claude, Opus)

Verdict: sound, with one small fix recommended before merge (below). No real coach call made.

## Checks run by Claude
- ruff format --check: 339 files already formatted. ruff check: all passed. lint-imports: 6 kept, 0 broken.
- pytest -q: 460 passed. CI "checks" and "rules" green. tools/pr_check.py passes on the updated PR body.
- PR body lacked the attribution lines; added by Claude.

## Parts A-D against the task file
- A: built as specified. `questions` field (1-300 chars, max 8), refusal "Ask your questions first, or send the plan, not both." in the existing check path, so at most 2 paid calls, no new loop (seen in a click-through: 2 tries, then the usual "failed twice" message, nothing saved, event log line with the token total). Questions stored in body and sent back to the coach on the next turn (conversation detail). Numbered list inside the same bubble.
- B: wording exactly as given. +149 words (cap 150), about +200 tokens per call plus about 30 for the schema description. Mostly cached.
- C: distance and calorie steps refused without ERG, inside repeats and with a target; allowed with ERG. Only checked when a workout is saved or a plan is accepted, so existing saved workouts still show and can be scheduled; editing one without ERG now refuses it (intended).
- D1: both tries listed in What the coach saw with Refused mark; double refusal now logs one event line with call kind and tokens. D2: proposal only, no numbers changed (Option 1 recommended: send best recent 5/8/20 min power in the plan part). D3: paragraphs display; checked by Claude at 1280 and 390 wide.
- Old messages: body without `questions` displays as before; no migration (body is JSON). Saved plan cards unaffected.

## Finding (fix before merge, small)
1. The coach cannot tell a Plan ahead chat from a general Coach chat: both are sent stage `chat`, and at the suggestions level (JP's setting) both carry the `plan` part and may send a plan card. The new wording tells the coach to put questions in `questions` whenever the athlete asks for a plan, but the code refuses `questions` outside a Plan ahead thread. So "plan my week" in a general chat costs a paid refused try, and can fail twice with nothing saved.
   Fix: accept `questions` in any chat call that carries the `plan` part (refuse only when it is missing); change house.md "In a planning chat" to "When the request has a `plan` part" and the schema description to match; test that a general chat at suggestions level accepts questions and one without a plan part refuses them.

## Minor (no action)
- Test constant PLAN_FIXES_METHODS_WORDS = 3668 while the base file counts 3667 with wc; harmless.
- Whether the real coach asks first and adapts can only be seen in a real Plan ahead call (JP's yes, about $0.20-0.30).

## Fix pushed (17 Dec, on JP's yes)
- Commit cc87eea on gemini/plan-ask-first: `questions` are accepted in any chat whose package has a `plan` part (Plan ahead, or Coach chat at the suggestions level) and refused otherwise ("Questions belong only in a chat with a `plan` part."). house.md now says "With a `plan` part, ..." (word count unchanged, cap kept at +149). Schema description and report updated.
- Tests: Coach chat at suggestions level accepts questions (1 call); Coach chat at questions level and ride replies refuse them (2 calls). ruff, lint-imports (6 kept) clean; 461 passed; CI checks and rules green. PR still a draft, not merged.
