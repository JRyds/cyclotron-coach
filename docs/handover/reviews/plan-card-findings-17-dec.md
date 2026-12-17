# First real Plan ahead call: JP's findings, 17 Dec 2026

Plan card 17-27 Dec, Coach chat conversation 9, "What the coach saw" /saw/8 (v2.3.2, claude-opus-5-5,
input 157 + 22,527 from cache, output 5,612 tokens). Collected with JP, nothing fixed yet. Each item needs investigating.

1. Figure names shown to the rider in brackets, e.g. (profile.typical.0.duration_min), (day.usual_load). "Usual load of 12.1" has no unit or meaning.
2. Workouts called "A" and "B" in the text; the card shows "Easy 20 min" and "4x1 min by feel". Letters introduced once, in brackets.
3. 3-minute rule dodged. JP's rule: without ERG, no step shorter than 3 minutes, ever. Coach read it as "no power-target step under 3 min" and gave 1-min efforts with no target. That is also why the 24 Dec chart shows same-height boxes. 17 Dec review already noted house.md lacks the rule.
4. Behind-the-curtain talk: "no published rule I can cite", "That's my way of working, not a published rule", app rules explained, "How I built it". Sourcing rules meant for us leak into the coach's voice.
5. Too many numbers (63.1, 58-62, 61, 31, 9.7 h). A coach says "sleep, HRV and resting HR all looked good".
6. Coach hands the decision back: "every ride is optional", "swap B for A, or A for rest. You decide". Possible sources: JP's own profile background ("Coach around treatment cycles and let morning readings and feel guide load") and the fatigue-step wording approved 16 Dec.
7. Treatment named, not used. Plan size comes from recent volume only.

## From "What the coach saw"
8. Treatment exists only as free text in profile background: CAPOX from 14 Dec, 2 weeks on, 1 week off, 6 cycles. No dates or cycle field. So cycle 1 = 14-27 Dec on tablets, 28 Dec-3 Jan off. The plan window 17-27 Dec is exactly the on-weeks; the coach did not mention the off week or plan around it.
9. "About one ride of around 20 minutes" over-reads the data: typical rides are 0.2 per week each (one ride each in 6 weeks). Weekly loads: 9 Nov 0, 16 Nov 0, 23 Nov 1 ride + walk, 30 Nov 1 ride, 7 Dec strength only, 14 Dec nothing.
10. 25 Nov ride is missing from the package's latest-activities list and from the weekly load (activity 21 absent), yet a 25 Nov coach note exists and CP points come from it (3 min 143 W, 7 min 110 W). Check whether it is hidden/labelled test, and whether that is right.
11. No strength in the plan, though the profile says strength, mobility and sarcopenia matter to JP and strength wording was added 16 Dec.
12. Coach settings: detail "full", encouragement "plenty", input level "questions". "Full" may explain the length; "plenty" encouragement is not visible in the tone.
13. Short-effort guidance ignores JP's own 1-minute record (163 W, 7 Oct) and sprint background; it falls back to "by feel" instead.
14. The "missed" 16 Dec sessions and the 17 Dec session are test placeholders ("Cycling Workout", "Cycling Workout test"); the coach treated them as real.
15. Output 5,612 tokens for a reply of about 600 words plus the card: most is probably the coach's thinking. Check cost.
16. The coach's instructions (house.md, methods.md, about 22,500 cached tokens) are not shown on this page, so they can only be checked in the repo.

Card display (from JP's screenshot): easy 20-min rides drawn as 5/10/5 blocks, all the same height; 24 Dec steps all one height.

## Claude's own additions (Opus pass, 17 Dec 09:35 Berlin)
18. The coach contradicts itself on targets: it says percent-of-FTP targets "could be well off" because FTP 105 W was set by feel, then gives the easy rides percent-of-FTP targets anyway (47-58 W and 58-68 W, from 105 W).
19. Easy ride targets are below JP's own usual easy riding: 58-68 W main block vs 71 W at set heart rate and 72 W on the 23 Nov steady ride. "Bottom of Power Z2" is only true for the main block; warm-up and cool-down (47-58 W) are below Z2.
20. 5-minute warm-up and 5-minute cool-down at almost the same power as the 10-minute main block: a 20-minute easy ride needs no structure.
21. Chart heights ignore power: on the easy rides the 45-55% warm-up and 55-65% main block are drawn the same height (JP's screenshot), not only the no-target steps on 24 Dec.
22. No step targets visible on the card: the page text says "Every step is listed below" and the steps with watts exist in the page, but JP's screenshot shows none of them. Check whether they are hidden (screen readers only / hover).
23. Hard-session logic mismatch: "no Above threshold rides so far this week" counts the week of 14 Dec, but B sits in the week of 21 Dec. And zero hard rides so far does not explain why there is only one.
24. Whether 4 x 1 min with 2 min easy is the VO2 max session the methods file describes: check against methods.md, do not assume.
25. Step labels "Bike" for the efforts and "Custom Power" read as Garmin export names, not words a rider uses.
26. Card summary lines end with a template fragment: "Because of your typical week of the last six weeks." twice.
27. The Calendar shows the whole plan card again (all four charts) above the month, so the month is pushed far down while a plan is open.
28. Week of 14 Dec on the Calendar says "0:00 (50:00 planned)": the 50 minutes include the two missed test sessions.
29. Profile data quality: "Other activities" holds "No injuries but about to start stage 2 capox for rectal canc" (cut off, and in the wrong field); injuries "none" is false with an empty list; goal text "no realy goal". Check whether the form cut the text at a length limit.
30. Weekly load is mostly walking (walk 30 vs ride 18 in the week of 23 Nov), so the "usual load" the plan is sized on is not riding load.
