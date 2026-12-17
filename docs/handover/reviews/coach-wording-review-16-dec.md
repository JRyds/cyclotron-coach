# Review of PR #23, coach wording (v2.2.1), 16 Dec 2026

Read-only review by Claude (Opus). Nothing changed, pushed or merged. Branch `gemini/coach-wording` at 9efe97f, base `claude/project-thread-rtr81y`.

**Verdict: sound, ready to merge.** The seven pieces are word for word the approved text. Two optional wording fixes and one data gap are listed for JP below.

## Files read
docs/HANDOFF.md, docs/TRACKER.md, docs/gemini/task-coach-wording.md, docs/reviews/coaching-wording-16-dec.md, docs/reviews/coaching-proposals-16-dec.md (sources part), docs/reports/coach-wording.md, the PR diff (9 files), PR #23 body, cyclotron/coach/house.md 30-45, cyclotron/coach/_package.py (packages), cyclotron/coach/_parts.py, cyclotron/coach/_checks.py 70-76, cyclotron/dataprofile/api.py, _more.py, _parts.py (what the coach is sent). docs/gemini/rules.md was not opened (the task file repeats the rules this review needed).

## Checks
1. Word for word: a script took every code block from the wording file and counted it in both files. All 9 new lines appear once in methods.md and once in D2 (methods.md 37, 67, 88, 119, 125-126, 130-132). The old line is in neither file. The diff shows no other change. D2 after `---` equals methods.md; test_methods_text_is_d2s passes. The task file's text matches the wording file.
2. Old overreaching line: removed; its words live once, inside "Staying tired" (methods.md 88). Nothing in code or docs points at it. The Bellinger row in the reference (section 18) was kept and reworded as the task asked.
3. "hard": "next to hard rides" (methods.md 132) is exactly the approved P2 wording, so Gemini was right to keep it. It is a small inconsistency in Claude's own wording file, which said to use "Above threshold". methods.md already uses "hard" as an ordinary word (lines 19, 46, 85), so the coach will probably read it as "hard rides", not as the band. Low.
4. Break card: the wording says "a break action the athlete confirms", only "with input level suggestions or when asked". That matches house.md 39-42 (the break action with start, end and kind, offered only at input level suggestions or when asked, nothing changes until the athlete accepts). _checks.py 74-76 rejects an unknown kind or an end before the start. There is no new action type and no code change.
5. Every case with no published rule says so in the coach's text: rest length (88), sleep target (88), week shape (131), strength placement (132), ranking events (125), pacing targets (126). No http, doi, HTML comment, author name or year is in methods.md (checked by a test, and by grep).
6. Reference rows keep ABSTRACT ONLY (Meeusen, Berryman, Abbiss and Laursen), SUMMARY ONLY (Rønnestad and Mujika) and CHAPTER TITLES ONLY (Friel, Allen and Coggan), plus "read", "first part read" and "not opened" for each source.
7. Tokens: 2,969 to 3,515 words = +546 words, about +764 tokens (words x 1.4). This matches the approved estimate.
8. Tests: 6 new tests in test_methods_text.py (97 lines). They check each piece once, the old line gone, no sources leaked, no "age" and no "hard" except the approved phrase, a word cap, and that the note call carries "Staying tired" and the break action. None of them is trivially true. They do not check every word of the approved text, so a later edit that changes a word inside a piece would pass. That is acceptable. Run here: `ruff check .` All checks passed; `ruff format --check .` 292 files already formatted; `lint-imports` 6 kept, 0 broken; `pytest -q` 374 passed, 1 warning. No file is over 300 lines.
9. Version: 2.2.1 in pyproject.toml and cyclotron/platform/api.py; tests/test_version.py passes.
10. CI "checks" and "rules" are both green on 9efe97f. GitHub says mergeable, clean; the base is an ancestor of the branch, so there are no conflicts. HANDOFF item 7 is ticked and has a section 7 line. TRACKER has the report, queue and branch rows. Commits carry the Gemini trailer. Nothing was built beyond the task.

## Problems (none block merge)
1. Low. In the PR body, "Clicked through every changed page" and "Compared side by side" are ticked, but no page changed. They should read "not needed: no page changed". This affects the PR body only.
2. Low. The new reference rows cite "methods.md 137" for the band words. That line is now 144. The citation was copied from the wording file, which was correct when it was written. Docs only.
3. Low, Claude's wording. B1 says "reviews of heavy lifting ... found". Only one review was read in full (Llanos-Lagos 2025); Berryman 2018 was abstract only and "not used for any number". "a review" would be exact.
4. Medium, data gap, not this PR's fault. The coach is not sent this week's rides with their intensity band. The package sends daily TRIMP (load), 6-week typical rides by kind (per-week average) and weekly hours and load by sport. So "when the week already holds two" (methods.md 67) and "about two sessions a week with Above threshold work" (130) rest on what the coach can infer from recent notes and kinds, not on a count. The coach is told never to invent a figure, so it should leave the rule unused rather than guess. That is unverified without a live run. "how far their W′ balance dropped on similar past efforts" (126) has the same issue: the W′ low point is in the current ride's figures, but it is unknown whether earlier comparable rides carry it.

## Overreach judgement
- No line prescribes loads, sets, reps, power targets or race targets; four lines forbid them. No line diagnoses ("never call it overtraining, never list medical causes"). No line pushes hard days; the new lines only limit them.
- The firmest rule is "Don't add a third because the athlete asks" (130). It rests on one review's proposal for well-trained and elite riders and on a study quoted by that review but not opened (Billat 1999). The line softens it ("as a guide, not a limit", "let them choose"), so it is acceptable.
- The strength claim gives "low certainty" and "never promise a gain". That matches the source.

## Not checked
No live coach call was run (no key, and a stand-in model cannot judge tone). How often strength comes up, when the break card appears, and whether the coach guesses the week's hard-session count can only be seen in real notes.
