# Gemini fix check report (D2 third pass)

Checked commits `9bad22d` and `6883be9` against `docs/d2/reviews/recheck-report.md` (74 points) and v1 (`CycloTron` at `1237691`). Summary: 60 **Fixed**, 13 **Fixed wrongly**, 1 **Missing**.

## 74-point fix check

1. **Fixed wrongly** — Fixed in `v1-rules-carried.md:230-231` (C.11.7), but `v1-coverage.md:24` and `sports-science-reference.md:386` still say `intensity.py` `needs FTP` (disagreeing with `app/intensity.py:6-7` and `app/processing.py:142-153`).
2. **Fixed** — Unrounded `> 120%` anaerobic / `> 105%` VO2 max / else threshold and no post-merge 95% re-check match `app/ride_parts.py:117-122, 134-137` (`v1-rules-carried.md:113-115`, `sports-science-reference.md:98`).
3. **Fixed** — `< 95%` upper bound, hard-effort cut, and `< 76%` average drop match `app/ride_parts.py:143-149` (`v1-rules-carried.md:116-118`, `sports-science-reference.md:99`).
4. **Fixed wrongly** — Fixed in `v1-rules-carried.md:127-128` (C.5.6), but `sports-science-reference.md:108` still says "Efforts other than sprints without structure get no suggestion", omitting sub-minimum structured efforts (`app/ride_parts.py:249-254`).
5. **Fixed wrongly** — `v1-rules-carried.md:32` (Part B #5) adds `ride_parts.py:117-160` in the `v2` column, but still cites `ride_parts.py:120-160` in the `v1` column.
6. **Fixed wrongly** — Fixed in `v1-rules-carried.md:143-144` (C.6.4), but `sports-science-reference.md:102` says "sweet spot 88 to under 95%", disagreeing with `app/steady_blocks.py:81-83` (where `94.0 < pct < 95.0` is tempo).
7. **Fixed wrongly** — `sports-science-reference.md:56` fixes Z7 to "150 and over", but `sports-science-reference.md:55` still names Z6 "Anaerobic capacity" instead of "Anaerobic" (`app/zones.py:23`, `v1-rules-carried.md:96`).
8. **Fixed** — Unconditional `max(timestamp, start_time + ceil(total_elapsed_time))` (and `start + elapsed` without timestamp) matches `app/fit_reader.py:165-168` (`v1-rules-carried.md:61-62`).
9. **Fixed** — Standing-still-only `"stop"` sections and start-order precedence match `app/sections.py:194-206` (`v1-rules-carried.md:157-159`).
10. **Fixed** — Indoor/no-altitude fallback chain (`len(laps) > 1` -> cycling+FTP steady blocks with `"unsteady"` -> `"whole"`) matches `app/sections.py:221-254` (`v1-rules-carried.md:160-162`, `sports-science-reference.md:123`).
11. **Fixed** — NP 30 s timer-time and 15 s (50%) window coverage rule matches `app/metrics.py:59-64` and `app/timeline.py:143-152` (`v1-rules-carried.md:74`).
12. **Fixed** — Baseline starting on the first counting Endurance ride after the last `training_break` (or first Endurance ride ever) matches `app/trends.py:287-305` (`v1-rules-carried.md:216-218`, `sports-science-reference.md:316`).
13. **Fixed** — `as_of(day)` limited to records, aerobic summary, and recovery norms matches `app/data_profile.py:376-384` (`v1-rules-carried.md:248-249`, `sports-science-reference.md:269`).
14. **Fixed** — 6w-vs-prev-6w EF, 6w-only drift, and single latest 10 kJ/kg durability match `app/data_profile.py:178-213` (`v1-rules-carried.md:242-243`, `sports-science-reference.md:262`).
15. **Fixed** — Left-PCO/balance qualification, all 5 fields `{median, low, high, rides}`, zero-standing skip, and unfiltered inclusion match `app/data_profile.py:322, 332-342` (`v1-rules-carried.md:245-247`).
16. **Fixed** — Three `TAG_GROUPS` (`Training`, `Tests`, `Rides and events`) and workout group usage match `app/activity_log.py:21-50` and `app/workouts.py:80` (`v1-rules-carried.md:193-195`).
17. **Fixed** — Fitness flag described on the combined fitness line (green up once per spell, red for 21 days down) matching `app/flags.py:405-423` (`sports-science-reference.md:299`).
18. **Fixed wrongly** — Added Part B #17 (`v1-rules-carried.md:44`) and updated C.19 (`v1-rules-carried.md:339`), but `v1-coverage.md:40` and `sports-science-reference.md:402` (`prompts/coach_notes_v11.md`) still claim `(every rule, checked line by line)` without noting the Part B #17 wording overrides.
19. **Fixed** — Part B #16 cites `coach_package.py:56-60, 572-609` and documents the change from single activity morning (60-day norms) to last 14 mornings plus 3 readings (`v1-rules-carried.md:43`, `sports-science-reference.md:185`).
20. **Fixed wrongly** — `sports-science-reference.md:246` and `sports-science-reference.md:271` add the 8-duration trim, but still state the coach gets the full data profile (including coverage and typical rides) with every call, contradicting `app/coach_package.py:612-637` and `v1-rules-carried.md:280-281` (C.14.5) with Part B still silent on sending the rest of the profile.
21. **Fixed** — Part B #7 cites `coach_notes.py:3-6, 249-299` and Part B #8 accurately states v1's Save-with-tag / button trigger at `routes/pages.py:380-393` (`v1-rules-carried.md:34-35`).
22. **Fixed** — Part A points to Part C.18 (`v1-rules-carried.md:13`), `W′ used` is removed from C.18 (`v1-rules-carried.md:330-335`), and C.14.9 records `coach_package.py:293-300` (`v1-rules-carried.md:288`).
23. **Fixed** — `sports-science-reference.md:159` now reads "below FTP and at or above it", matching `app/ride_parts.py:266-267`.
24. **Fixed** — Part D includes both tuple-unpacked pairs: `BELOW_Z1`/`ABOVE_MAX` (`v1-rules-carried.md:1070-1071`) and `CLIMBPRO_START`/`CLIMBPRO_COMPLETE` (`v1-rules-carried.md:544-545`).
25. **Fixed** — All 478 module-level uppercase constants across all 70 files in `app/`, `app/routes/`, `app/migrations/`, and `tools/` at commit `1237691` are listed in Part D with exact line numbers and full uncut values.
26. **Fixed** — `load.py` row now cites `Section 4; annex C.4 (7-day resting HR: annex Part B 2)` (`v1-coverage.md:15`, `sports-science-reference.md:377`).
27. **Fixed** — `coach_timeline.py` row now cites `Sections 5 and 12 (no note for multisport); annex C.7, C.1.10` (`v1-coverage.md:19`, `sports-science-reference.md:381`).
28. **Fixed** — `progress.py` row drops Section 13 and cites `Section 16; annex C.11; estimated FTP: Decided by JP 2` (`v1-coverage.md:22`, `sports-science-reference.md:384`).
29. **Fixed** — `trends.py` row drops Section 4 and cites `Sections 9, 16; annex C.4, C.11` (`v1-coverage.md:23`, `sports-science-reference.md:385`).
30. **Fixed** — `health.py` row aligns with Section 9, Part B #11 (stress), Part B #16 (3 added coach readings), and Decided by JP 1 (`v1-coverage.md:32`, `sports-science-reference.md:394`).
31. **Fixed** — All 10 `SUMMARY_KEYS` (including moderate/vigorous intensity minutes and resting calories) are accounted for in `v1-coverage.md:33`, `sports-science-reference.md:395`, and `v1-rules-carried.md:85-88` (C.2.7).
32. **Fixed** — `same_workout` (any sport, `counts` filter) is now in `v1-rules-carried.md:289-290` (C.14.10), `sports-science-reference.md:245`, and cited in `v1-coverage.md:43` / `sports-science-reference.md:405`.
33. **Fixed** — `coach_notes.py` row now cites `tag needed first: annex Part B 9` (`v1-coverage.md:44`, `sports-science-reference.md:406`).
34. **Fixed wrongly** — `v1-coverage.md:47` and `sports-science-reference.md:409` say `birth date included: annex Part B 13`, but `v1-rules-carried.md:40` (Part B #13) still omits `birth_date` (listing only `FTP, max HR, weight`).
35. **Fixed** — `plan.py` row now separates label copy (Section 5, C.5.10) from matching/session rules in `annex Part E 25` (`v1-coverage.md:55`, `sports-science-reference.md:417`).
36. **Fixed** — `connect_delivery.py`/`workout_fit.py` row and C.17.4 accurately distinguish FIT `"active"` from Connect type 7 `"other"` (`v1-coverage.md:56`, `sports-science-reference.md:418`, `v1-rules-carried.md:327-328`).
37. **Fixed** — `card_training.py` row now cites `screen figures: annex Part E 30` (`v1-coverage.md:65`, `sports-science-reference.md:427`).
38. **Fixed** — `stress` is removed from the `card_health.py` row (`v1-coverage.md:66`, `sports-science-reference.md:428`).
39. **Fixed** — `activity_page.py`/`activity_data.py` row now points standing %, L/R balance, and W′ used to `annex C.14.7, C.14.9, section 13` (`v1-coverage.md:68`, `sports-science-reference.md:430`).
40. **Missing** — `v1-coverage.md:69` and `sports-science-reference.md:431` (`routes/pages.py`) are unchanged and still point `W′ used %` to `Sections 4, 16; annex C.9, C.11`, none of which mentions it.
41. **Fixed** — `routes/settings.py`/`routes/profile.py` row distinguishes set HR `60-200 bpm` from max HR `120-230 bpm`, cites `C.1.9 (ERG forward only)`, Part D, and Part E 28 (`v1-coverage.md:70`, `sports-science-reference.md:432`).
42. **Fixed wrongly** — `v1-coverage.md:72` and `sports-science-reference.md:434` (`migrations/`) cite `Annex Part D (SQL section), C.13 and Part E`, but `spin-up default 0` is not in Part D, C.13, or Part E (only `C.8.3`, `v1-rules-carried.md:173`), and `athlete_weight` is in Part D's `migrations/0002_new_data_model.py` section rather than the SQL section.
43. **Fixed** — `display.py` moved out of plumbing into `Files that hold figures for screens` citing `Annex C.2.8` (`v1-coverage.md:71`, `sports-science-reference.md:433`, `v1-rules-carried.md:89-90`).
44. **Fixed** — `tools/effort_sweep.py` accurately described as comparing Claude API low, medium, and high effort levels (`v1-coverage.md:76`, `sports-science-reference.md:438`).
45. **Fixed** — Timeline edge cases match `app/timeline.py:80-81, 196, 208-211` (Part E 1, `v1-rules-carried.md:1192`).
46. **Fixed** — FIT reading edge cases match `app/fit_reader.py:62-64, 77-79, 171-193` (Part E 2, `v1-rules-carried.md:1193`).
47. **Fixed** — Processing edge cases match `app/processing.py:98-111, 156-183, 201-259` (Part E 3, `v1-rules-carried.md:1194`).
48. **Fixed** — Metrics edge cases match `app/metrics.py:41-140` (Part E 4, `v1-rules-carried.md:1195`).
49. **Fixed** — Zone boundary and zero-handling rules match `app/zones.py:53, 69-80, 97` (Part E 5, `v1-rules-carried.md:1196`).
50. **Fixed** — Ride zone table and `COMPARE` periods match `app/activity_zones.py:33, 62, 88-105` (Part E 6, `v1-rules-carried.md:1197`).
51. **Fixed** — TRIMP error and no-HR return rules match `app/load.py:30-31, 42` (Part E 7, `v1-rules-carried.md:1198`).
52. **Fixed** — Ride parts and energy split edge cases match `app/ride_parts.py:68-288` (Part E 8, `v1-rules-carried.md:1199`).
53. **Fixed** — Steady block edge cases match `app/steady_blocks.py:68-111` and `0014_p1_data_model.sql:25` (Part E 9, `v1-rules-carried.md:1200`).
54. **Fixed wrongly** — C.7.6 (`v1-rules-carried.md:165`) fixes the 50%-rule scope, but `v1-rules-carried.md:1201` (Part E 10) says "laps are called 'step' when the ride followed a workout", whereas `app/coach_timeline.py:76, 105` checks `fit_workout` table presence only (not `processing.py`'s stricter "workout followed" rule in Part E 3).
55. **Fixed** — Workout execution edge cases match `app/execution.py:70-191` (Part E 11, `v1-rules-carried.md:1202`).
56. **Fixed** — Data profile records/coverage/typical edge cases match `app/data_profile.py:81-167` (Part E 12, `v1-rules-carried.md:1203`).
57. **Fixed wrongly** — `v1-rules-carried.md:1204` (Part E 13) calls `whr_series()` "The weekly series", whereas `app/progress.py:188-200` computes the watts-at-set-HR series on each counting Endurance ride day (over a 28-day window), not weekly.
58. **Fixed** — Trends edge cases match `app/trends.py:118-434` (Part E 14, `v1-rules-carried.md:1205`; minor precision note on `0` vs `"none"` below).
59. **Fixed** — Tag check start date (Part B #18, `v1-rules-carried.md:45`), float tolerance, and total zone time match `app/tag_check.py:21-59` and `0020_tag_check.sql:13-25` (Part E 15, `v1-rules-carried.md:1206`).
60. **Fixed** — Suggestions rounding, one-per-kind cap, and Garmin reminder date check match `app/suggestions.py:45-134` (Part E 16, `v1-rules-carried.md:1207`).
61. **Fixed wrongly** — `v1-rules-carried.md:1208` (Part E 17) says "The weekly limit counts every flag found in the last 7 days", disagreeing with `app/flags.py:518-521` and C.13.1 (which exclude `weekly_exempt` rules: recovery, FTP raise, max HR raise), and says "before a block starts" instead of "before a break starts" (`app/flags.py:362-364`).
62. **Fixed** — FTP, CP, weight precedence, and Garmin weigh-in/BMI rules match `app/ftp.py`, `app/athlete_profile.py`, and migrations 0014/0016 (Part E 18, `v1-rules-carried.md:1209`).
63. **Fixed** — Stored ride field rules match `app/activity_store.py:208-690` and `0005_session_figures.sql:156-165` (Part E 19, `v1-rules-carried.md:1210`).
64. **Fixed** — All six coach prompt rules are present in `coaching-methods.md` (`:18, :66, :67, :72, :74, :139`) and listed in Part E 29 (`v1-rules-carried.md:1220`).
65. **Fixed** — Coach package rules match `app/coach_package.py:179-900` in Part E 20 (`v1-rules-carried.md:1211`) and `sports-science-reference.md:240`.
66. **Fixed** — Coach note schema and refusal rules match `app/coach_notes.py:73-188` (Part E 21, `v1-rules-carried.md:1212`).
67. **Fixed wrongly** — Part D fixes `NOTE_STYLE` (`v1-rules-carried.md:794`), but `v1-rules-carried.md:1213` (Part E 22) says "a goal with a measure needs a figure", disagreeing with `app/profile_models.py:129-135` (`metric_needs_measure` requires `measure` when `type == "metric"` and forbids it otherwise; `target` is optional).
68. **Fixed** — Onboarding rules match `app/onboarding.py:3-549` (Part E 23, `v1-rules-carried.md:1214`, plus full `SYSTEM` in Part D `v1-rules-carried.md:757`).
69. **Fixed** — Workout validation rules match `app/workouts.py:5-316` and `0021_workouts_to_connect.sql:49-127` (Part E 24, `v1-rules-carried.md:1215`).
70. **Fixed** — Plan matching and session-lifecycle rules match `app/plan.py:11-358` (Part E 25, `v1-rules-carried.md:1216`).
71. **Fixed** — Connect delivery and FIT encoding rules match `app/connect_delivery.py:94-599` and `app/workout_fit.py:18-146` (Part E 26, `v1-rules-carried.md:1217`).
72. **Fixed** — Sync fallback, full 14-entry `TYPE_SPORTS` (Part D `v1-rules-carried.md:943`), and sleep-gated today+yesterday fetch match `app/sync.py:127-455` (Part E 27, `v1-rules-carried.md:1218`).
73. **Fixed** — Entry limits and DB invariants match `routes/settings.py`, `routes/pages.py`, `routes/profile.py`, and migrations 0002/0005/0015 (Part E 28, `v1-rules-carried.md:1219`).
74. **Fixed** — Screen figures and full `BANDS` (`v1-rules-carried.md:891`) are accounted for in Part E 30 (`v1-rules-carried.md:1221`; see contradiction with `v1-coverage.md:66` below).

## Other problems found

- **Coverage copies diverge on their intro paragraph**: `v1-coverage.md:3` still says "after Antigravity's audit" and omits Part E, while `sports-science-reference.md:365` says "after Gemini's two checks" and lists Part E.
- **Contradiction on `card_health.py` introduced by `6883be9`**: `v1-coverage.md:66` and `sports-science-reference.md:428` mark all of `card_health.py` (`overnight HR, SpO2, respiration, sleep need, steps, weight`) as `Annex C.18 and Part E 30, left out (Decided by JP 3)`, contradicting `v1-rules-carried.md:1221` (Part E 30, which says Home and Health card figures including `sleep need, bedtime regularity, Garmin HRV status, steps, weight change` are carried where 2.0/2.1 screens show them), `v1-rules-carried.md:335` (C.18, which sends overnight HR, breathing rate, and steps to the coach per Part B #16), and `sports-science-reference.md:183` (§9, which keeps weight, steps, overnight HR, and breathing rate).
- **Onboarding form fields disagree across files**: `sports-science-reference.md:19` adds `Sex` to the onboarding form and `v1-coverage.md:47` / `sports-science-reference.md:409` say Part B #13 includes `birth_date`, while `v1-rules-carried.md:40` (Part B #13) lists only `FTP, max HR, weight`.
- **Malformed comment in Part D**: `v1-rules-carried.md:1094` (`routes/pages.py:420`, `COACH_LANDING`) has `coach-questions", "note": "#coach-note"}` in the `v1 comment` column (extracted by splitting on `#` inside the string literal; v1 line 420 has no comment).
- **Ordered list numbering in `sports-science-reference.md` §15**: `sports-science-reference.md:296-297` combines items 3 and 4 on one item (`3. **FTP raise and 4. max HR raise:**`) followed by `5. **Load level:**`, causing Markdown renderers to renumber items 5–9 as 4–8.
- **Duplicate profile-proposal bullet in `coaching-methods.md`**: Adding `coaching-methods.md:74` left an older overlapping bullet at `coaching-methods.md:77` (each omits half of the rule: `:74` has whole-section shape, `:77` has "nothing changes unless they accept" and the FTP/max HR/weight prohibition).
- **Minor return-value imprecision in Part E 14**: `v1-rules-carried.md:1205` says recovery, sleep, and weight markers return `"none"` when today is judgeable and day −1 or −2 is missing; in `app/trends.py:217-267`, recovery and sleep return integer `0` while weight returns `"none"`.
