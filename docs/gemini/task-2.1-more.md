# Tasks 6 to 9

Read `docs/gemini/rules.md` and `docs/HANDOFF.md` first.

## 6. Weekly summary (`gemini/2.1-weekly`, held for review)
Build the weekly summary as a `coach` thread kind (D3 section 10, D4 Home notice "Weekly summary ready" then
Coach chat; tokens are spent only when the athlete clicks). Use the package from your task 5 draft; every choice
JP hasn't confirmed stays marked in `docs/HANDOFF.md` section 4. Port nothing that changes the ride note flow.

## 7. 2.1 screens (`gemini/2.1-web`, based on `gemini/2.1-flags`, held for review)
D4 (`docs/d4/screens.md`) already signed these off: Home "For you" lines for flags (positive and negative) and
suggestions; flags shown as the app's own text, worded by the coach only on "Ask the coach"; Accept/Decline cards
for new FTP, max HR, CP and tests. Take markup and styles from v1's final pages (rule 11: v1 `_flags.html`,
`_suggestions.html`, `coach_messages.html`). Click through phone and laptop sizes as in rule 16.

## 8. Layout check (report only)
For every v2 page, open v1's equivalent (sibling `CycloTron` repo, `origin/main`) and list, per page, where the
markup, layout or styles differ and whether v2's different function explains it. Write
`docs/reviews/layout-vs-v1.md`, push to the live branch. Don't fix anything: Claude and JP decide.

## 9. Coverage check (report only)
`docs/d3/traceability.md` maps each annex row (`docs/d2/v1-rules-carried.md`) to its module and release. For every
row owned by a 2.0 module, find where the code does it (file and line) or mark it missing. Write
`docs/reviews/coverage-2.0.md`, push to the live branch.
