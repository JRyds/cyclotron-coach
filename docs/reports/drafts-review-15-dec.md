# Review: Gemini's weekend drafts (Claude, 15 Dec 2026)

Read-only review. Nothing built. Sources are file:line on `claude/project-thread-rtr81y` (v2), PR #3 branch
`claude/project-thread-qro3b7`, and v1 `JRyds/cyclotron` `origin/main` (`1237691`).

## 1. Activity page (`docs/drafts/one-stop-activity-page.md`) — sound

Matches v1's activity page; data claims hold (streams keep every numeric FIT column, `activities/_store.py:61`;
`sets_json` stored, `_store.py:138-139`). PR #3's stops at 3 min (D2 STOP_MIN_S) instead of the draft's 2 is right.

Unbuilt items in PR #3, recommendation each:
| Item | In v1? | Data there? | Recommend |
|---|---|---|---|
| W/kg switch | yes, `activity_page.html:20` | weight is dated in `athletes.values_on`; PR #3 already uses it for the curve (`_ride_tables.py:157-163`) | yes |
| Zone-coloured chart lines and route | yes, `activity.js:157-260`, `activity_page.html:47,69` | power/HR streams + zones | yes |
| Strength Sets tab | yes, `activity_page.html:141` | `sets_json` | yes |
| L/R balance in Stats | yes, `sport_display.py:176` | session field; decoder exists `dataprofile/_rides.py:9` | yes |
| "← Calendar" back link | no (v1 only "← Activities", `activity_page.html:27`) | n/a | yes (agreed in draft; Calendar now exists) |
| kJ/kg in Efforts | no (v2 addition in draft) | `kj_before` per effort (`analysis/_efforts.py:74`) ÷ dated weight; blank when no weigh-in | yes |
| Power, % FTP, HR on Climbs | no climbs table in v1 | not in bundle: climbs hold length/gain/grade only (`analysis/_efforts.py:22-38`) | yes, as a small `analysis` change plus re-run of stored rides |
| Temperature on Z2 blocks (PR #3 dropped it) | n/a | `steady_blocks` store `temperature_c` for the same blocks (`analysis/_cycling.py:96-101`) | yes |

PR #3's stated reason for dropping kJ/kg and Z2 temperature ("not stored") does not hold; see the table.

## 2. Progress page (`docs/drafts/progress-page.md`) — fix, then JP's yes

1. Goal histories must use the existing goal measures `watts_at_z2`, `best_5min`, `best_20min`
   (`athletes/_profile_clean.py:18-25`); the draft names `watts_at_set_hr`, which is not a measure.
2. `target_value` changes the stored goal shape (today `target` is free text, 120 chars, `_profile_clean.py:121`).
   No new table, but the profile form and coach package change too. Needs JP's yes.
3. Recent wins numbers (90 days, 8 rows, "after 2 rides", 60 min ride) are Gemini proposals, not sourced. Mark as
   proposals; D4 puts records in Home For you (`docs/d4/screens.md:29`), so moving them is a visible change for JP.
4. Moving "What your rides show" out of Settings changes D4 (`screens.md:68`) and the menu to 6 items: JP's call.
No v1 Progress page exists; layout from v1 `_card_coach_data.html` + v2 cards, as the draft says. Build after M2
(the consistency card needs planned sessions; fallback exists).

## 3. Milestone 2 planned sessions (`docs/drafts/m2-planned-sessions.md`) — sound, 2 small fixes

Checked against v1: limits (`app/workouts.py:67-77,442`) and match-only-when-missed (`_cal_pop.html:40-44`,
`routes/calendar.py:281`) are as the draft says. Matching on today too is a good fix.
1. Table list differs from D3 §2 (`docs/d3/technical-design.md:224`: `calendar_goals`, `calendar_versions`, no notes
   table). Update D3 in the same branch.
2. Open items: allow Unmatch (keep an intent the athlete set); keep `.fit` download for Milestone 4.

## 4. Milestone 3 coach month (`docs/drafts/m3-coach-month.md`) — fix

1. Post-ride edits reach 7-14 days, but D2 §12 item 11 sends only "the current plan and this week's sessions"
   (`docs/d2/sports-science-reference.md:254`). Widen the package to next week, or limit edits to this week.
2. D2 quotes in §3 checked and found word for word. The outside numbers in §4 (Friel 40-50% recovery week, Seiler
   "2 hard sessions a week", "103-110% FTP" for Seiler 2013, CTS 90%/70% consistency) are unknown: not checked here.
   Seiler 2013 exists (PubMed 21812820); the FTP figure is not confirmed. Nothing goes into D2 until quoted.
3. JP's 3 preferences (Base/Build loop by decoupling, reactive testing only, never cram missed sessions) can go into
   D2 §11 as his choices.
Build after M2 is live.
