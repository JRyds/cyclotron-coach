# Tasks 3 and 4: 2.1 `suggestions` and `flags` modules (backend only)

Read `docs/gemini/rules.md` and `docs/HANDOFF.md` (sections 2 and 6) first. Held for Claude's review.

## Scope
- **`suggestions`** on `gemini/2.1-suggestions`: D3 section 1 table and section 10; tables in D3 section 2
  (`suggestions_items`, `suggestions_tests`); v1 rules in annex C.10 and E.16, test labels C.9.3, the break signal
  in D3 line "fourth signal". `refresh()` finds suggestions from `analysis` signals and `trends`; accept writes
  through `athletes.add_value()` then `analysis.reprocess_from()`; decline records it.
- **`flags`** on `gemini/2.1-flags`, based on the suggestions branch: v1's nine rules, levels, weekly limit and repeat
  rules (annex C.13); tables `flags_rules`, `flags_items`; gives Home the app's own text. No coach call here.
- Both: no web pages yet (Home wiring comes after Claude's review), no change to any 2.0 module's `api.py` unless
  unavoidable; if it is, stop and write why in `docs/HANDOFF.md` section 4.

## Done when
1. Every v1 rule in C.10 and C.13 is implemented with v1's values, or listed as a question for Claude with the
   reason. v1's tests ported as pass/fail checks. Module added to `BUILT` in `tests/test_annex_constants.py`.
2. ruff, lint-imports (contracts kept) and all tests pass on the branch.
3. `docs/HANDOFF.md` section 4 says "ready", with the commit id and a short list of judgement calls you made.
