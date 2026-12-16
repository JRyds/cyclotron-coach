# CycloTron Coach screens (D4)

Agreed with JP in the thread "Design the app's screens", 10 Dec 2026. All of it is agreed.
Look: v1's palette from `JRyds/cyclotron` `app/static/style.css` (ground #191919, panel #1f1f1f, Tron cyan #5cd6ff accent,
v1 zone colours, Open Sans), for now (JP). Phone layout first, widening on a laptop.

## How the look is settled (JP, 10 Dec)

No separate visual design step. The `web` module is built on v1's `app/static/style.css` and its components (30 px controls, spacing, one style for every action). Home and the activity page are built first and shown to JP before any other screen is built. The mock-up page from 10 Dec was for fields only.

## Principles (JP)

- Home shows the figures and glances about the athlete that they would otherwise have to ask the coach for. Tap any figure for its history.
- The app is a coach, not Garmin Connect: nothing redraws what Garmin shows.
- Nothing spends tokens without the athlete pressing a button.
- A conversation with the coach ends in something to act on.

## Menu

Home, Activities, Coach, Settings. Plan joins in 2.2. First-login setup is not in the menu.

## Home

1. **For you** (notifications). Each line only routes into the agreed flow; none spends tokens:
   - "<ride>: ready for coaching" opens the activity page, where the athlete presses Get coaching.
   - "Coach note ready" / "Coach replied" opens that activity's conversation.
   - Open checks that hold back coaching (tag check, "what was this break?"). Breaks are asked about only once they have ended and only if they end after sign-up; one tap answers (Easy week, Training break, Illness, Other), no coach call (JP 11 Dec).
   - Flags and suggestions (D2 sections 10 and 15), up and down: FTP looks low, test suggested, max HR above set, fitness line green or red, FTP retest signs, recovery, load before past breaks, intensity mix off, sleep, weight, test after a break.
   - ~~New records~~ moved to the Progress page (JP 16 Dec): the 21 power durations, best block EF and best durability are shown on Progress only, see `docs/drafts/progress-page.md`.
   - "Weekly summary ready" (2.1).
   Each flag shows the app's own text and figures. Tapping opens Coach chat; "Ask the coach" spends the tokens.
2. **This morning:** resting HR, HRV, sleep against the athlete's normal. Missing = "no data from Garmin".
3. **Your figures** (tap for history): FTP with estimated FTP from rides beside it, CP and W′, max HR, weight (from Garmin), fitness/fatigue/form, 7-day load against usual, fitness line, durability, cycling VO2 max, EF.
4. **Intensity mix** (JP): low / middle / high over 7 days, 4 weeks or 6 weeks, against the chosen mix. In 2.0.
5. **Latest activities**, each with Open in Garmin Connect.

## Figure history

Line over time with a range switch, the value now, one sentence on how it is worked out, dated points. Values set by a test or an accepted suggestion show as steps.

## Activities

Every activity newest first: date, sport, name, duration, NP for rides, coaching status. Show hidden brings hidden ones back with Unhide. Tap opens the activity.

## Activity (coaching page)

Where the athlete presses **Get coaching** and is coached. Not a ride display (JP: needs more thought; current content):
Open in Garmin Connect; "What did you set out to do?" (Unstructured, Easy, Steady, Hard, Test with the six tests; JP 11 Dec, replaces the ride label); RPE and feel boxes only when the Edge didn't record them; the coach's questions, then the note, then the conversation; only the figures the coach quotes; What the coach saw under each coach message; menu: hide. A ride marked as a test gets its result card in 2.1.

## Coach chat

Anything not about one ride (illness, goal change, "why is my HRV down"), flags opened from Home, and the weekly summary (2.1): Home notice, then Coach chat, then a button that writes it. The summary covers the finished week, built from the stored per-ride bundles (D2 section 12), never reprocessed; its package is specified in D3.

## Action cards (agreed, JP)

When the coach proposes a change, a card under its message has Accept and Decline. Nothing changes without Accept; every card and answer is kept. Kinds:
new FTP, max HR or CP (2.1; saved from its date, rides reprocessed from then, reminder to copy zones into Garmin); a test written out
(on the plan in 2.2, on the Edge in 2.3, copied by hand before); next session or plan change (2.2); coach profile update; intensity mix choice; marking days as a break or illness.

## Settings

Layout (JP 11 Dec): every page takes its layout and styles from the equivalent page in v1's final version (1.1.1):
Settings uses v1's section list (Your numbers, Coach settings, Coach profile, What your rides show, Garmin key, Event
log; Admin: Anthropic key and model), Home v1's cards, Activities v1's list rows, the activity page v1's columns and
figure history v1's card page.

Your numbers (FTP, max HR, set HR; dated, with method); zones as % with watts and bpm, prompt to copy into Garmin; intensity mix choice;
coach settings (default: suggestions, standard, measured; JP); **What the coach knows** (editable coach profile from the first-login chat, read-only rider profile: records, coverage, typical rides, aerobic trend, capacity, load, recovery norms, pedalling); Garmin status; hidden activities; account; admin-only Anthropic key and model.

## First-login setup

Form (name, time zone, sex, birth date, FTP, max HR with how each is known, power meter, chest strap), Garmin key (90 days of history including weigh-ins fetched in the background), then the goals chat ending in the coach profile.

## Later

Plan calendar and workout page (2.2); Garmin Connect sign-in for sending workouts (2.3). Designed once their research is done.

## Changes made to D2 and D3 from this

- Weight: a required Weight (kg) field on /setup (30-200 kg, JP 16 Dec); Garmin weigh-ins replace it from their date. Not in Settings (D2 section 1, D3 section 5).
- Coach settings default: suggestions (D3 section 5).
- Flags: no longer worded by the coach automatically; worded only on "Ask the coach" (D2 section 15).
