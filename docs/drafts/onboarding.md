# New onboarding for CycloTron Coach: draft, 17 Dec 2026

**State: JP approved the mock-up layout and locked the Step 5 goal/event fields on 17 Dec alongside the modular coaching architecture (`docs/d2/coaching-architecture.md`). Next: merge PR #43 (docs/mock-up), then build Onboarding.**

Draft only. Nothing is built. Written for what today's coach (v2.4.1) needs. Where this differs from the profile task file
in PR 40 (`docs/gemini/task-profile-structure.md`), this draft wins.

How to read the tags:
- **[Published]**: published coaching practice, with the source.
- **[Our own]**: our own choice. No published rule exists, or we did not find one.
- **[Today]**: how the app works now, read in the code on branch `claude/project-thread-rtr81y`.

What I found in today's code, in short:
- First login is two forms: `/setup` (name, numbers, Garmin key), then `/setup/profile`. The profile form has 12 sections and 9 free-text boxes. [Today]
- The coach gets the whole profile as raw JSON in every call (`coach/_package.py` `athlete_part`). [Today]
- The coach's rules use only 4 profile answers: training days, ERG, intensity mix and goals. No rule uses sport background, who you ride with, training style, bikes, bike fit or the biomechanics box. [Today: searched `house.md` and `methods.md`]
- Nobody asks how much time you have each day, which days you do strength, your main event, or when you are away. So the coach asks these in Plan ahead every time (`methods.md` "Ask before you plan"). [Today]
- The old first-login coach chat (`coach/onboarding.md`, the `onboarding` stage in `house.md`) is no longer used by any page. Its stage line is still sent in every call. [Today]
- There is no Start again. Old notes and question threads (the last 5 of each) reach the coach whatever the profile says now. [Today]

---

## 1. Summary: every step, in order

| Step | Screen | What it asks | What the coach does with it |
|---|---|---|---|
| 1 | Your account and Garmin (`/setup`, as today) | Name, time zone, sex, birth date, weight, FTP and how you know it, max HR and how you know it, power meter, chest strap, Garmin key | Nothing directly: the app uses the numbers to work out every ride. FTP "how known" feeds the existing FTP check in plans. |
| 2 | Your week | Days you can ride and the time you have on each; trainer and ERG | Plans rides only on those days and never longer than that day's time. ERG decides whether short steps are allowed. |
| 3 | Other regular sessions | Strength, walking, running and so on: how often, which days, how long, and whether it tires the legs | Plans rides around them and does not ask about them in Plan ahead. |
| 4 | Days away | Up to 5 date ranges when you can't ride (holiday, work, other) | Plans nothing on those days. |
| 5 | Goals | Up to 3 goals, each with a figure or an event and a date; one marked main | Plans back from the main goal's date, tapers before an event, mentions progress only when the data bears on it. |
| 6 | Injuries | Any current or past injury that affects riding: where, current or past, a short note | Coaches around a current injury and never plans what the note says to avoid. |
| 7 | How the coach works with you | What the coach does, detail, encouragement, intensity mix, one short notes box | Sets note length, praise, whether it suggests, and which intensity mix it checks your weeks against. |
| 8 | Check and save | A read-only summary of steps 2 to 7, with Change links | Nothing reaches the coach until you press Save. |

After step 8 you land on Home. Garmin keeps sending your last 90 days in the background (as today). Nothing is coached automatically: you press Get coaching on a ride, or Plan ahead on the Calendar (as today).

Later, Settings > What the coach knows shows the same steps 2 to 7 as sections, each with its own Save, plus the **Start again** button (section 4).

---

## 2. Each screen

Layout comes from v2's own stylesheet and pages: the `_form.html` rows (label beside the field on a laptop, above it on a phone), `settings-sub` headings, `item-group` boxes for repeated rows, `choice-grid` tick boxes, as on today's `/setup` and profile pages. Each step is its own page with "Step N of 8", Back and Next. **[Our own]** Answers are kept as a draft until step 8, so a half-finished onboarding never reaches the coach. **[Our own]**

### Step 1. Your account and Garmin (today's `/setup`, two changes)

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| name | Name | short text | 1-60 characters | yes | none |
| time_zone | Time zone | choice | today's list | yes | Europe/Berlin |
| sex | Sex | choice: Female, Male | | yes | none |
| birth_date | Birth date | date | 1900 to before today | yes | none |
| weight | Weight (kg) | number | 30-200 | yes | none |
| ftp | FTP (W) | number | 30-600 | no | empty |
| ftp_method | How do you know your FTP? | **choice** (was free text): A 20-minute test, A ramp test, Another test, From a hard ride or race, My own guess | | only if FTP is given | none |
| max_hr | Max heart rate (bpm) | number | 120-230 | yes | none |
| max_hr_method | How do you know your max heart rate? | **choice** (was free text): A max test, Highest seen on a hard ride or race, My own guess | | yes | none |
| power_meter | I ride with a power meter | tick box | | no | off |
| chest_strap | I wear a chest strap | tick box | | no | off |
| garmin_key | Garmin Personal API key | password | | yes | none |
| key_expires | Key expiry date | date | | no | empty |

- Limits are today's (`athletes/_profile.py`). [Today]
- The two "how do you know" boxes become choices so the coach and the plan's FTP check can tell a test from a guess. [Our own] The 20-minute test (FTP = 95% of the 20-minute average) is Coggan and Allen's method, already in `docs/d2/sports-science-reference.md` line 197. [Published]
- Start again never touches step 1. [Our own]

### Step 2. Your week

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| days | Days you can usually ride | 7 tick boxes | | at least 1 | none ticked |
| minutes per ticked day | Time you have that day | choice: 30 min, 45 min, 1 h, 1 h 30, 2 h, 3 h, 4 h or more | | yes, for each ticked day | 1 h |
| trainer | Indoor trainer | choice: Smart trainer, Rollers, Basic trainer, No indoor riding, Other | | no | Not set |
| trainer_other | Which trainer | short text | 40 characters | only for Other | empty |
| erg | Do you ride workouts in ERG mode? | choice: Yes, No | hidden unless Smart trainer | no | Not set |

- The longest day replaces today's separate "Long ride day" box. [Our own]
- The time choices are our own steps; nothing published sets them. [Our own]
- "Power indoors comes from" is dropped: the rides already show whether there is power. [Our own]
- The coach already builds each week from training days and the last 6 weeks of riding (`methods.md` Planning). New: it also keeps each ride within that day's time. [Our own]
- ERG: without ERG every timed step is at least 3 minutes (`house.md`). This is JP's own rule. [Our own]

### Step 3. Other regular sessions

One row per kind of session, at most **6 rows**, no kind twice. A row is saved only when Kind is chosen.

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| activity | Kind | choice: Strength or bodyweight, Walking, Hiking, Running, Swimming, Yoga or mobility, Other | | yes | none |
| name | Which activity | short text | 40 characters | only for Other | empty |
| times | Times a week | choice 1-7 | | yes | 1 |
| days | Usual days | 7 tick boxes | no more days than Times a week | no | none |
| minutes | Usual length | choice: 15, 20, 30, 45, 60, 90, 120 min | | yes | 30 |
| legs | Does it tire your legs? | choice: Yes, A little, No | | yes for Strength, Running, Hiking; hidden otherwise | Not set |
| note | Note | short text | 100 characters | no | empty |

- The kinds are the sports the app already stores from Garmin (`activities/_store.py`). [Today]
- Placing rides around strength days: no published rule says where strength fits next to hard rides (`reviews/coaching-wording-16-dec.md`, gap 2). The "tires your legs" question and the rule "no hard ride the day after a leg-tiring session" are **[Our own]**.
- Heavy strength work improved cycling economy and short-burst power, with low certainty: Llanos-Lagos et al. 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC12881108/ . This is already in `methods.md`. [Published]

### Step 4. Days away

At most **5 rows**. Rows whose end date has passed are hidden from this screen but kept.

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| from | From | date | today or later | yes | none |
| to | To | date | on or after From, at most 60 days after it | yes | none |
| kind | Why | choice: Holiday or travel, Busy with work or family, Other | | yes | Holiday or travel |

- Stored as training breaks in the existing break table (`trends_breaks`), so the load charts already understand them. Kinds map to today's `training_break` and `other`. [Our own]
- The coach plans nothing inside a break. [Our own]
- During a busy spell, endurance holds for up to 15 weeks on 2 sessions a week if some intensity is kept. This is already in `methods.md`. [Published: as sourced in `docs/d2/sports-science-reference.md`]
- The 60-day limit per row is our own guard against typing mistakes. [Our own]

### Step 5. Goals

At most **3 goals**. Every goal needs a date. Exactly one is "Main" when there are any goals. A tick box **"Maintenance"** lets you skip dated goals (hold current fitness, steady riding, no peak or taper).

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| kind | Kind of goal | choice: A figure, An event | | yes | A figure |
| measure | Which figure | choice: FTP, Best 5-minute power, Best 20-minute power, Watts at the middle of Power Z2 | | figure only | none |
| target | Target | number, unit shown (W) | 30-600 W | figure only | none |
| event_name | Event name | short text | 60 characters | event only | empty |
| event_type | Type of event | choice: Gran fondo, Race, Brevet, Multi-day | | event only | Gran fondo |
| days | Number of days | number | 2-30 | Multi-day only | empty |
| distance | Distance (km) | number | 1-10,000 | no | empty |
| climbing | Climbing (m) | number | 0-20,000 | no | empty |
| by | By (date) | date | after today | yes | none |
| main | Main goal | choice (one across all goals) | | yes if any goal | first goal |

- Specific goals lead to better results than vague "do your best" goals: Locke and Latham 2002, https://goal-lab.psych.umn.edu/orgpsych/2020/readings/5.%20Motivation/Locke%20&%20Latham%20(2002).pdf . That is why every goal needs a figure or an event, and a date. [Published]
- Plan back from the event date and taper about two weeks before it, cutting volume 41-60% and keeping intensity: Bosquet 2007, https://pubmed.ncbi.nlm.nih.gov/17762369/ . This is already in `methods.md`. [Published]
- "Main goal" answers the coach's own question "with several events, ask which one matters most" (`methods.md`), so it is not asked again, and selects the active discipline module (`docs/d2/coaching-architecture.md`). [Our own]
- `Weight`, `Something else`, `Time trial` and `Other` are dropped (JP, 17 Dec): every goal choice maps directly to a coaching mode or discipline module, and the coach never sets weight targets. [Our own]
- The target limits come from today's FTP limits. [Today]
- With **Maintenance** ticked, the coach plans steady maintenance riding with no peak or taper. [Our own]

### Step 6. Injuries

First: **"Any injury or pain that affects your riding?"** (Yes / No, required). Yes shows rows, at most **5**.

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| area | Where | choice: Knee, Hip, Lower back, Neck or shoulder, Hand or wrist, Foot or ankle, Other | | yes | none |
| area_other | Where exactly | short text | 40 characters | only for Other | empty |
| status | Now or in the past | choice: Now, In the past | | yes | Now |
| note | What makes it worse, or what to avoid | short text | 100 characters | no | empty |

- No means none, and an empty list with "none" unticked can no longer happen (item 29 in `reviews/plan-card-findings-17-dec.md`). [Our own]
- "If the athlete says they are ill or injured, coach around it" and "Never diagnose" are already in `methods.md`. [Today]

### Step 7. How the coach works with you

| Field | Label | Type | Limits | Required | Default |
|---|---|---|---|---|---|
| input_level | What the coach does | choice: Reviews only, Questions, Suggestions (help text as today) | | yes | Suggestions |
| detail | Detail | choice: Brief, Standard, Full | | yes | Standard |
| encouragement | Encouragement | choice: Measured, Moderate, Plenty | | yes | Measured |
| intensity_mix | Intensity mix | choice: Pyramidal, Polarised, Threshold, Not sure | | yes | Not sure |
| notes | Anything else the coach should know | text box | **500 characters**, 4 rows | no | empty |

- Defaults are JP's from 10 Dec (`athletes/_coach_profile.py`). [Today]
- Pyramidal and polarised give similar results; recreational riders may do better with pyramidal: Oliveira et al. 2024, https://pmc.ncbi.nlm.nih.gov/articles/PMC11329428/ . This is already in `methods.md`. [Published]
- One notes box at 500 characters replaces three overlapping boxes ("Your typical week now", "Anything else about how you like to train", "Anything else the coach should know"). The cap is [Our own] (open decision 3).
- The coach follows any rule written here (`methods.md` "Follow any rule the athlete has written"). [Today]

### Step 8. Check and save

A read-only list of every answer from steps 2 to 7, grouped by step, each group with a "Change" link back to its step. Button: **"Save and go to Home"**. Line under it: "The coach reads this with every ride and plan. You can change it any time in Settings, What the coach knows." [Our own]

---

## 3. Compared with today's profile

| Today | New | Old saved data goes to |
|---|---|---|
| Sport background (5,000) | **Dropped** (no rule uses it; the rides show the history) | Kept in the old profile version, not sent |
| Who you ride with (solo/group/mixed) | **Dropped** (no rule uses it) | Old version |
| Your typical week now (600) | **Replaced** by step 2's time per day | Merged into notes (see below) |
| How you train (structured/unstructured/mixed) | **Dropped** (no rule uses it) | Old version |
| Intensity mix | Kept, step 7 | Moved as is |
| Anything else about how you like to train (600) | **Merged** into notes | Notes |
| Training days and long day | Kept as days plus **time per day**; long day = longest day | Days moved; time per day "not set" until saved |
| Indoor trainer (free text) | Choice, step 2 | Matched to a choice by plain word, else Other |
| Power indoors comes from | **Dropped** | Old version |
| ERG | Kept, step 2 | Moved as is |
| Bikes (no cap), each with notes and fit numbers (5,000) | **Dropped** (no rule uses them; power meter is on step 1) | Old version |
| Bike fit or biomechanics notes (5,000) | **Dropped** (no rule uses it) | Old version |
| Injuries (no cap) and injuries note (600) | Step 6, at most 5, choice of area, 100-character note | Area matched by plain word, else Other; note cut only by moving the rest into notes |
| Other activities (name 60, note 300, no cap) | Step 3 structured rows, at most 6 | Matched by plain word (as PR 40 part E); times and minutes "not set" until saved |
| Goals (no cap, type, measure, target text, number, date, words) | Step 5, at most 3, date required, one main | Moved where they fit; missing date or number shown as "not set" until saved |
| Coach settings | Step 7 | Moved as is |
| Anything else the coach should know (5,000) | Notes, 500 | Old notes, then old typical-week text, then old training-preferences text, each as its own paragraph |
| Away dates, main goal, time per day, leg-tiring sessions | **New** | |

The conversion saves a **new** profile version (source "migration"). The old version stays in the database untouched, so nothing is lost. [Our own] A converted profile that breaks a new limit (for example notes over 500) keeps its text whole; the page shows a plain message and asks for it to be shortened on the next save. [Our own, as PR 40 part E]

Because JP's and Sofia's profiles are test data until re-onboarding (memory, 16 Dec), the simpler path is: convert, then JP presses Start again and goes through the new steps. The conversion still exists so the app never breaks on old data.

---

## 4. Start again

Where: Settings > What the coach knows, at the bottom, a red button **"Start again"**. [Our own]

It **clears** (deletes for this athlete only):
- The coach profile, every version (steps 2 to 7).
- Every coach note, question, answer and reply on rides.
- Every Coach chat and Plan ahead conversation.
- Every coach card (profile, test, intensity mix, break, plan), open or decided.
- Future sessions the coach placed on the Calendar that are not ridden yet (open decision 4).
- Future away dates entered in step 4.

It **keeps**:
- Rides, their figures, and what you wrote on them (what you set out to do, notes, RPE, feel).
- Health data from Garmin.
- Set numbers: FTP, max HR, weight, CP and W′, with their dates; ride settings (set HR, spin-up).
- Step 1 answers, the Garmin key, your login.
- Your own Calendar sessions and notes, your workouts, past breaks.
- The coach cost log (needed for spending), without the text of any call.

Confirmation screen (its own page, not a pop-up):

> **Start again?**
>
> This deletes what the coach knows about you, every coach note and chat, and every coach plan card. Coach sessions planned from tomorrow on are removed from your Calendar.
>
> Your rides, health data, FTP, max heart rate and weight stay as they are.
>
> This can't be undone in the app. Last night's backup still has the old data.
>
> Type START to confirm: [ ______ ]
>
> [Start again]   [Cancel]

After it, you go to step 2 of the onboarding. Step 1 is skipped because nothing in it was cleared. [Our own]

The nightly backup exists today (`sync/api.py` `backup_if_due`). [Today]

---

## 5. How the answers reach the coach

- **Shape:** the profile is sent as compact JSON, one key per step, with empty fields left out and the app's own short names (for example `"days":{"Mon":60,"Sat":180}`). It stays JSON rather than sentences because the coach proposes profile changes in the same shape. [Our own; technical choice]
- **Where:** in the cached `athlete` part, as today, so it costs full price only when it changes.
- **Size, measured** (characters divided by 4, the rough rule; the repo has no token counter):
  - A typical filled profile (3 days, 2 other sessions, 1 away range, 2 goals, 1 injury, 200 characters of notes): **about 200 tokens**.
  - Everything at its cap (7 days, 6 rows, 5 away ranges, 3 goals, 5 injuries, 500-character notes): **about 1,050 tokens**.
  - Today: about 400-800 tokens for a filled profile, and about 3,750 or more at worst (`reviews/profile-structure-17-dec.md`).
- **Cap:** a test fills every field to its limit and fails if the sent profile is over **1,200 tokens** by the same rule. [Our own]
- **Coach text changes:** about +80 words in `methods.md` Planning (time per day, other sessions and legs, away dates, main goal, "never ask what the profile answers"), and about −110 words from `house.md` and the system text (the unused `onboarding` stage line and `onboarding.md`; `onboarding.md` was sent only to the dead chat). Net: about the same or slightly fewer tokens per call. [Our own; estimate, to be measured in the build]
- **Plan ahead asks less:** the "Ask before you plan" bullet lists "days they lift, other activities, days off". After this, those come from the profile, so the coach asks only about how the legs feel and anything the profile marks "not set". [Our own]

---

## 6. The rule for old notes

**Rule:** the coach is sent nothing written before the **profile start**. The profile start is the time of the last save of the whole onboarding (step 8) or of any section in Settings. A profile change the athlete accepts from a coach card does **not** move it, because that change came from the same conversation. [Our own]

What this means:
- `recent_notes` and `recent_threads` in every package skip anything older than the profile start.
- A ride note, chat or plan conversation from before the profile start stays readable, with the line: "Written before your profile changed on <date>. The coach doesn't see this conversation any more." Its reply box is replaced by "Start a new conversation" (Coach chat) or "Get coaching again" (a ride). [Our own]
- Open cards from before the profile start are marked superseded and can't be accepted. [Our own]
- A Settings save that changes nothing (same answers) does not move the profile start. [Our own]

Why this rule: it is simple to test, and it means a topic removed from the profile can't come back through an old conversation. The cost is that after any profile edit the coach loses its last 5 notes as context until new ones are written. (Open decision 2 offers the softer version.)

---

## 7. Sofia's first login

- JP ticks "Sign-up open" in Settings, Anthropic (as today; it closes by itself once the second account exists). Sofia makes her own login. [Today]
- She sees step 1 with her own Garmin key, then steps 2 to 8. Nothing of JP's is shown or prefilled. Every table carries the athlete's own id. [Today]
- The coach uses the shared Anthropic key (as today), but every call is built from her profile, rides and notes only. [Today]
- Her Start again clears only her data. [Our own]

---

## 8. Tests and the real-coach check

Automatic tests (made-up athletes, fake coach):
1. Each step refuses a missing required field and each over-limit value with a plain message, and keeps what was typed.
2. Caps: 7th other-session row, 6th away range, 4th goal, 6th injury, notes over 500 characters, each refused.
3. Goals: a goal without a date refused; two "main" goals refused; "Maintenance" saves with no dated goals; Multi-day without Number of days refused.
4. Draft: leaving at step 4 sends nothing to the coach; step 8 Save sends it all.
5. Conversion: an old-format profile with every old section filled converts as in section 3; run twice changes nothing; the old version is still stored.
6. Start again: deletes exactly the "clears" list and nothing in the "keeps" list (count rows in every table before and after); goes to step 2; a second athlete's data is untouched.
7. Old-notes rule: a note and a chat from before the profile start are not in the next package; ones after it are; a coach-card profile change does not move the start; old threads show the line and no reply box; open old cards become superseded.
8. Size: a profile at every cap renders to at most 1,200 tokens by the chars-divided-by-4 rule.
9. Package: the coach gets the new shape and none of the dropped sections.
10. Click-through on a test copy at laptop and phone widths: all 8 steps, Back and Next, Settings sections, Start again with and without typing START.

Real-coach check (needs JP's yes, about $0.30, on JP's server after he has been through the new steps):
- One Plan ahead call. Pass if: rides only on his ticked days and within each day's time; no hard ride the day after a leg-tiring session; nothing on away days; plan points at the main goal; the coach does **not** ask about strength days, other activities or days off; it does not mention anything from before the profile start.
- One Get coaching on a ride. Pass if: no question the profile already answers.

---

## 9. Open decisions for JP

1. **Drop the sections no rule uses** (sport background, who you ride with, training style, bikes, bike fit, biomechanics, indoor power source)?
   Recommendation: **yes**. The coach never acts on them today, and your rides already show the riding history and power. Yes means they are not asked and not sent. Old text stays in the old profile version.
2. **Old-notes rule: which saves move the cutoff?**
   (a) Any profile save from the form or Settings (section 6), or (b) only Start again and the full onboarding.
   Recommendation: **(a)**. It is the only version where a removed topic can never come back. The cost: after an edit, the coach has no earlier notes to compare with until new ones are written.
3. **Notes box size: 500 characters?** (PR 40 said 2,000; today it is 5,000.)
   Recommendation: **500**. Steps 2 to 6 now hold what used to go in it, and a short box stops it filling with things the coach can't act on.
4. **Start again removes future coach-planned Calendar sessions?**
   Recommendation: **yes**, those not yet ridden. They came from coach conversations that Start again deletes. Your own sessions stay.
5. **Up to 3 goals (PR 40 said 5)?**
   Recommendation: **3**, with one main. The coach plans for one goal at a time anyway.
6. **PR 40 (structured profile task file)**: close it and write one new task file from this draft once you say yes?
   Recommendation: **yes**. This draft covers all of PR 40's parts and goes further, so building PR 40 first would mean changing the same forms twice.

Next: JP says yes or no to each of the 6 decisions. Then step 3 (the clickable mock-up of the 8 steps, from v2's own styles) needs JP's yes before it starts.
