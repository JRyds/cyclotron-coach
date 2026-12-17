# Progress mockup checked against PR #17 draft (Claude, read-only, 16 Dec 2026)

## What I read
- Mockup: docs/drafts/mockups/progress.html (560 lines, read in full; SVG icon paths skipped) and mockups.css (61 lines), branch gemini/progress-mockup, 5711341.
- PR #17 branch claude/project-thread-e2vxm1: docs/drafts/progress-page.md, docs/gemini/rules.md, docs/reports/progress-and-activity-mockups.md, docs/reviews/progress-page-review-16-dec.md.
- Sources on the mockup branch: docs/d2/sports-science-reference.md (section 5 line 97, section 6, section 8 line 173, section 16 lines 311-326), cyclotron/science/_metrics.py:28-31 and :86-110, cyclotron/trends/_aerobic.py:85-125, cyclotron/dataprofile/_parts.py:101-124, cyclotron/dataprofile/_more.py (VO2 note), cyclotron/web/templates/settings/rider.html, web/_rider.py, web/_history.py:17, web/_history_guides.py, web/static/style.css, docs/reports/real-ride-check.md (lines 12, 76-88, 102, 173), v1 app/static/style.css (origin/main 1237691).
- Not read: Gemini's chat with JP on 12 Dec; real ride data.

## Line by line
| # | Mockup says | Source says | Verdict |
|---|---|---|---|
| 1 | Records table has 21 rows: 5 s, 10 s, 15 s, 30 s, 1, 2, 3, 5, 7, 10, 12, 15, 20, 30, 45 min, 1 h, 1 h 30, 2, 3, 4, 6 h | science/_metrics.py:28: 1, 2, 5, 10, 15, 20, 30 s; 1, 2, 3, 5, 7, 10, 12, 20, 30, 60 min; 2, 4, 5, 6 h (also D2 section 5 line 97). Mockup lacks 1 s, 2 s, 20 s, 5 h; adds 15 min, 45 min, 1 h 30, 3 h. Both are 21 rows | Draft right. Mockup list is not the app's |
| 2 | Durability "after 15 kJ/kg" (win row, Aerobic row) | _metrics.py:30 and D2 section 8 line 173: 10, 20, 30, 40. Gemini's real-ride-check.md (line 12, 76-88): on 20 real rides 10 fires 9/20, 20 fires 1/20, 30 and 40 fire 0/20, 15 would fire 4/20; it recommends adding 15 | Real open question for JP. Draft is right to build 10/20/30/40 meanwhile, but its sentence "the real rides rarely reach 10 kJ/kg" is wrong: Gemini's report says 10 fires on 9 of 20 rides. Fix the sentence |
| 3 | Watts at Z2 goal card: "+4.5% since baseline" (no label) | D2 section 16: the fitness line averages EF % and watts %; watts alone = whr / baseline whr - 1 (_aerobic.py:106-110); baseline needs 42 days and 5 rides | Draft right (watts only, labelled). Mockup label is ambiguous |
| 4 | Z2 pop-up: "Fitted across steady endurance rides at your set HR" | D2 section 16: median power of minutes within 4 bpm of set HR over 4 weeks; straight-line fit only when under 5 such minutes | Draft right |
| 5 | FTP pop-up: "steady upward steps every 2-3 months" | web/_history_guides.py "ftp": moves only when you update FTP; no source for 2-3 months | Draft right (use existing guide) |
| 6 | Real effort column: yes / no only | rider.html: also shows "(N W)" when the best real effort differs from the record | Draft right (keeps it) |
| 7 | Six classes: goal-grid, win-row, profile-cols, rec-link, disclosure-panel, goal-target (plus win-body/meta/ride/detail, goal-target) | Only in mockups.css. Not in v2 style.css, not in v1 style.css | Draft is consistent with rule 7 (v1/v2 patterns). Look may differ from what JP saw: JP's call |
| 8 | "Edit goals" opens Settings, Coach profile#goals | JP 16 Dec: goals are set with the coach, link opens Coach chat; Settings profile has no id="goals" | Draft right (later decision) |
| 9 | "4-week plan consistency ... break weeks excluded" | D2 section 11 says nothing about excluding break weeks | Draft right (drops it, "done" = matched session) |
| 10 | Aerobic panel has rows "Z2 block EF (6 weeks) 1.42 (11 blocks)" and "Latest durability 214 W" | dataprofile/_parts.py:122-123 already stores z2_block_ef_6w and durability_latest, but today's rider.html does not show them. Draft section 19 says "exactly as rider.html shows them today", so both rows would be dropped | Real open question for JP (data exists, small to show) |
| 11 | Load table note "(easier week)" on 16 Nov | rider.html shows only hours, load, by type; no easier-week note | Draft right (not carried). Mockup invented it |
| 12 | FTP row "since 14 Oct 2026 (20-min test)" | rider.html shows "W since date" only | Draft right unless the test method is stored: unknown |
| 13 | Range buttons 6w / 3m / 1y, 1y selected | web/_history.py:17: 6w, 3m, 1y, All; default 3m | Draft right (reuses existing pop-out) |
| 14 | Sample numbers: FTP 240 from a 20-min test on 14 Oct (= 95% of at least 252.6 W) but all-time 20 min = 249 W | D2 section 16: test sets FTP to 95% of best 20 min | Sample data inconsistency only, nothing to build |
| 15 | Wins, YTD, consistency arithmetic (92%, 138 h 40, 26 weeks to 14 Jun) | Adds up | Fine |
| 16 | Menu: Home, Activities, Calendar, Progress, Coach, Settings | Draft 1.3 same | Match |
| 17 | Typical rides, recovery range, technique, capacity wording, VO2 note | Match rider.html columns and wording (VO2 note shortened) | Match |

## PR #17 needs three small text changes before merge
1. Section 2 item 14 (and 5b): replace "the real rides rarely reach 10 kJ/kg" with Gemini's actual figures (10 fires 9/20, 20 fires 1/20, 30/40 0/20, 15 would fire 4/20).
2. Section 2 item 16 and the line in the intro: "The mockup itself was not opened (it is on JP's laptop)" is now stale; the mockup is on gemini/progress-mockup and was checked.
3. Section 2 item 19: add JP's answer on the two extra Aerobic rows (item 10 above).
