# Gemini fix check report (third pass)

Checked commits `9bad22d` and `6883be9` in `cyclotron-coach` (`claude/project-thread-s9esd3`, commit `674bef7`) against `JRyds/cyclotron` at commit `1237691` (`v1.1.1`) and the 74 points in `docs/d2/reviews/recheck-report.md`. Summary: **57 Fixed**, **16 Fixed wrongly**, **1 Missing**.

## 74-point check

1. **Fixed wrongly** — `v1-rules-carried.md:230` (C.11.7) is fixed, but `v1-coverage.md:24` and `sports-science-reference.md:386` still say `needs FTP` for `intensity.py` (`app/intensity.py:6-7, 73-90`).
2. **Fixed** (`v1-rules-carried.md:113-115`, `sports-science-reference.md:98`).
3. **Fixed** (`v1-rules-carried.md:116-118`, `sports-science-reference.md:99`).
4. **Fixed wrongly** — `v1-rules-carried.md:127-128` (C.5.6) is fixed, but `sports-science-reference.md:108` still says `"Efforts other than sprints without structure get no suggestion"`, omitting structured efforts below minimum total time (`app/ride_parts.py:247-254`).
5. **Fixed wrongly** — `v1-rules-carried.md:32` (Part B #5) added `ride_parts.py:117-160` in the v2 column, but its v1 column still cites `ride_parts.py:120-160`.
6. **Fixed wrongly** — `v1-rules-carried.md:143-144` (C.6.4) is fixed, but `sports-science-reference.md:102` says `"sweet spot 88 to under 95%"`, putting `94.0 < pct < 95.0` in sweet spot instead of tempo (`app/steady_blocks.py:81-83`).
7. **Fixed wrongly** — `sports-science-reference.md:56` fixed Z7 (`150 and over`), but `sports-science-reference.md:55` still names Z6 `"Anaerobic capacity"` instead of `"Anaerobic"` (`app/zones.py:23`).
8. **Fixed** (`v1-rules-carried.md:61-62`).
9. **Fixed** (`v1-rules-carried.md:157-159`).
10. **Fixed** (`v1-rules-carried.md:160-162`, `sports-science-reference.md:123`).
11. **Fixed** (`v1-rules-carried.md:74`).
12. **Fixed** (`v1-rules-carried.md:216-218`, `sports-science-reference.md:316`).
13. **Fixed** (`v1-rules-carried.md:248-249`, `sports-science-reference.md:269`).
14. **Fixed** (`v1-rules-carried.md:242-243`, `sports-science-reference.md:262`).
15. **Fixed wrongly** — `v1-rules-carried.md:245` (C.12.6) says `"off days included"` but omits open tag checks (`app/data_profile.py:322` does not filter by `counts`, so both off days and open tag checks are included).
16. **Fixed** (`v1-rules-carried.md:193-195`).
17. **Fixed** (`sports-science-reference.md:299`).
18. **Fixed wrongly** — `v1-rules-carried.md:44` (Part B #17) and `:339` (C.19) are fixed, but `v1-coverage.md:40` and `sports-science-reference.md:402` still say `(every rule, checked line by line)` for `coach_notes_v11.md` without noting the Part B 17 wording exception.
19. **Fixed** (`v1-rules-carried.md:43`, `sports-science-reference.md:185`).
20. **Fixed wrongly** — `sports-science-reference.md:246, 271` added the 8-duration trim, but still claim the coach receives the rest of the section 13 data profile (`coverage`, `typical rides`, `capacity`, `load`, `technique`, `VO2 max`, `durability`), disagreeing with `app/coach_package.py:612-637, 860-879` and `v1-rules-carried.md:280-281` (C.14.5) with Part B silent.
21. **Fixed** (`v1-rules-carried.md:34-35`).
22. **Fixed** (`v1-rules-carried.md:13, 288, 330-335`, `v1-coverage.md:68`, `sports-science-reference.md:430`).
23. **Fixed** (`sports-science-reference.md:159`, `v1-rules-carried.md:132`).
24. **Fixed** (`v1-rules-carried.md:544-545, 1070-1071`).
25. **Fixed** (all 478 module-level uppercase constants across all 70 Python files in `app/`, `app/routes/`, `app/migrations/`, and `tools/` are listed in Part D with full uncut values matching commit `1237691`).
26. **Fixed** (`v1-coverage.md:15`, `sports-science-reference.md:377`).
27. **Fixed** (`v1-coverage.md:19`, `sports-science-reference.md:381`).
28. **Fixed** (`v1-coverage.md:22`, `sports-science-reference.md:384`).
29. **Fixed** (`v1-coverage.md:23`, `sports-science-reference.md:385`).
30. **Fixed** (`v1-coverage.md:32`, `sports-science-reference.md:394`).
31. **Fixed** (`v1-coverage.md:33`, `sports-science-reference.md:395`, `v1-rules-carried.md:85-88`).
32. **Fixed** (`v1-coverage.md:43`, `sports-science-reference.md:245, 405`, `v1-rules-carried.md:289-290`).
33. **Fixed** (`v1-coverage.md:44`, `sports-science-reference.md:406`).
34. **Fixed wrongly** — `v1-coverage.md:47` and `sports-science-reference.md:409` cite `birth date included: annex Part B 13`, but `v1-rules-carried.md:40` (Part B #13) still lists only `FTP, max HR, weight` and omits `birth_date` (and `sex`).
35. **Fixed** (`v1-coverage.md:55`, `sports-science-reference.md:417`, `v1-rules-carried.md:1216`).
36. **Fixed** (`v1-coverage.md:56`, `sports-science-reference.md:418`, `v1-rules-carried.md:327-328`).
37. **Fixed** (`v1-coverage.md:65`, `sports-science-reference.md:427`, `v1-rules-carried.md:1221`).
38. **Fixed** (`v1-coverage.md:66`, `sports-science-reference.md:428`).
39. **Fixed** (`v1-coverage.md:68`, `sports-science-reference.md:430`).
40. **Missing** — `v1-coverage.md:69` and `sports-science-reference.md:431` (`routes/pages.py`) still point `W′ used %` to `Sections 4, 16; annex C.9, C.11`, none of which mentions it (it is in Section 7, Section 12, and annex C.14.9).
41. **Fixed** (`v1-coverage.md:70`, `sports-science-reference.md:432`, `v1-rules-carried.md:1096-1107, 1219`).
42. **Fixed wrongly** — `v1-coverage.md:72` and `sports-science-reference.md:434` (`migrations/`) cite `Annex Part D (SQL section), C.13 and Part E`, but `spin-up default 0` is only in `v1-rules-carried.md:173` (C.8.3) and is absent from Part D, C.13, and Part E.
43. **Fixed wrongly** — `v1-rules-carried.md:89-90` (C.2.8), `v1-coverage.md:71`, and `sports-science-reference.md:433` state `display.py` half-up rounds `"every stored and shown figure"` with Python's `round()` used `"only where Part E says so"`, disagreeing with `app/display.py:5` and v1's computation modules (`metrics.py`, `load.py`, `processing.py`, `ride_parts.py`, `steady_blocks.py`, `execution.py`, `data_profile.py`, `trends.py`, `vo2max.py`), which round stored figures with Python's `round()`.
44. **Fixed** (`v1-coverage.md:76`, `sports-science-reference.md:438`).
45. **Fixed** (`v1-rules-carried.md:1192`).
46. **Fixed** (`v1-rules-carried.md:1193`).
47. **Fixed** (`v1-rules-carried.md:1194`).
48. **Fixed** (`v1-rules-carried.md:1195`).
49. **Fixed** (`v1-rules-carried.md:1196`).
50. **Fixed** (`v1-rules-carried.md:1197`).
51. **Fixed** (`v1-rules-carried.md:1198`).
52. **Fixed** (`v1-rules-carried.md:1199`).
53. **Fixed** (`v1-rules-carried.md:1200`).
54. **Fixed wrongly** — `v1-rules-carried.md:1201` (Part E #10) says `laps are called "step" when the ride followed a workout`, disagreeing with `app/coach_timeline.py:76`, which checks only `fit_workout` presence rather than `processing.py`'s `workout_followed` rule (Part E #3).
55. **Fixed** (`v1-rules-carried.md:1202`).
56. **Fixed** (`v1-rules-carried.md:1203`).
57. **Fixed** (`v1-rules-carried.md:1204`).
58. **Fixed wrongly** — `v1-rules-carried.md:1205` (Part E #14) says recovery, sleep, and weight markers return `"none"` when today is judgeable and day −1 or −2 is missing; in `app/trends.py:227, 239`, recovery and sleep return integer `0` (only `weight_marker` at `:266` returns `"none"`).
59. **Fixed** (`v1-rules-carried.md:45, 1206`).
60. **Fixed** (`v1-rules-carried.md:1207`).
61. **Fixed wrongly** — `v1-rules-carried.md:1208` (Part E #17) says `"The weekly limit counts every flag found in the last 7 days"`, disagreeing with `app/flags.py:519` (counts only non-exempt flags across all statuses), and writes `"before a block starts"` instead of `"before a break starts"`.
62. **Fixed** (`v1-rules-carried.md:1209`).
63. **Fixed** (`v1-rules-carried.md:1210`).
64. **Fixed** (`coaching-methods.md:18, 66-67, 72, 74, 139`, `v1-rules-carried.md:1220`).
65. **Fixed** (`v1-rules-carried.md:1211`, `sports-science-reference.md:240`).
66. **Fixed** (`v1-rules-carried.md:1212`, `coaching-methods.md:72`, `v1-rules-carried.md:508`).
67. **Fixed wrongly** — `v1-rules-carried.md:1213` (Part E #22) says `"a goal with a measure needs a figure"`, disagreeing with `app/profile_models.py:129-135` (`Goal.metric_needs_measure`), which requires `measure` on `type == "metric"` goals and forbids `measure` on non-metric goals (it never requires a target figure).
68. **Fixed** (`v1-rules-carried.md:1214, 757`).
69. **Fixed wrongly** — `v1-rules-carried.md:1215` (Part E #24) calls `hr_below`/`hr_above`/`power_below`/`power_above` `"below/above" targets` instead of duration kinds (`app/workouts.py:38-46, 197-204`) and says a second target must be `"of a different kind"` rather than a different `FAMILY` (`app/workouts.py:57-64, 210-211`).
70. **Fixed** (`v1-rules-carried.md:1216`).
71. **Fixed** (`v1-rules-carried.md:1217`).
72. **Fixed** (`v1-rules-carried.md:1218, 943`).
73. **Fixed** (`v1-rules-carried.md:1219`).
74. **Fixed** (`v1-rules-carried.md:1221`).

## Other problems found

- **Coverage copies do not match (`v1-coverage.md:3` vs `sports-science-reference.md:365`)**: `v1-coverage.md:3` still says `"after Antigravity's audit"` and omits Part E, while `sports-science-reference.md:365` says `"after Gemini's two checks"` and includes Part E.
- **Contradiction on `card_health.py` / Health card figures (`v1-coverage.md:66` & `sports-science-reference.md:428` vs `v1-rules-carried.md:1221` Part E #30 & `sports-science-reference.md:183`)**: Commit `6883be9` marked `card_health.py` (`overnight HR, SpO2, respiration, sleep need, steps, weight`) as `"Annex C.18 and Part E 30, left out (Decided by JP 3)"`, contradicting Part E #30 (`v1-rules-carried.md:1221`), which states those Health card figures (`sleep need, bedtime regularity, Garmin HRV status, steps, weight change`) are carried where 2.0/2.1 screens show them, and conflicting with Part B #16 / §9 (overnight HR, breathing rate, and steps go to the coach).
- **Contradiction on `activity_zones.py` (`v1-coverage.md:14` & `sports-science-reference.md:376` vs `v1-rules-carried.md:1197` Part E #6 & `:330-335` C.18)**: The coverage table keeps `activity_zones.py` (`Section 3; screens for D3`), whereas commit `6883be9` changed Part E #6 to `"which v2 leaves out (C.18)"`, and C.18 does not list `activity_zones.py` or ride zone tables.
- **Contradiction on onboarding form fields (`sports-science-reference.md:19`, `v1-coverage.md:47`, `v1-rules-carried.md:40` Part B #13)**: `sports-science-reference.md:19` puts `Sex` on the onboarding form and `v1-coverage.md:47` cites Part B #13 for `birth date`, while Part B #13 lists only `FTP, max HR, weight`.
- **Duplicate bullet in `coaching-methods.md` (`coaching-methods.md:74` & `:77`)**: Commit `9bad22d` added a second profile-proposal bullet at `:74` without merging it into the existing one at `:77`.
- **Ordered list numbering skip (`sports-science-reference.md:296-297`)**: §15 combines `3. FTP raise and 4. max HR raise` on one item and starts the next at `5.`, so Markdown renders items 5–9 as 4–8.
- **Part D comment parse glitch (`v1-rules-carried.md:1094`)**: `routes/pages.py:420` `COACH_LANDING` has a garbled v1 comment column (`coach-questions", "note": "#coach-note"}`) from splitting on `#` inside the string literal (value column is intact).
- **Part D SQL section coverage (`v1-rules-carried.md:1173-1186`)**: Lists only `flag_rules` (`0011`, `0017`) and `watts_per_beat` (`0014`), omitting other SQL views/checks referenced by `v1-coverage.md:72` (`cycling_zone_shares_view`, `spin_up_s` default 0, `activity_effort` view, `sleep_end_utc > sleep_start_utc`, BMI `10..80`).
