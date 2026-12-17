# Coach profile: free text, other activities, structure (17 Dec, v2.4.0, read-only)

"Read" = I opened the code. "Inferred" = worked out from it, not run.

## Short answers
1. **Your worry is partly right.** The profile is saved as one document and every coach call sends all of it (read: coach/_package.py:44-52). Most boxes are free text with a length limit, but the **lists have no limit** (read: web/_profile.py:15 says bikes, injuries, goals and other activities "have no cap"). Nothing grows on its own, though: each save replaces the profile. It only grows when a person (or the coach, via an Accept card) adds to it.
2. **"Other activities" is only a name (max 60 characters) plus a note (max 300).** It is not linked to anything CycloTron tracks, and nothing in the code turns it into a schedule or a Calendar entry. So "3 bodyweight sessions a week, 40 minutes" today is just words the coach reads.

## (a) Every field in the profile (read: athletes/_profile_models.py, _coach_profile.py:16-29)
Free text (limit in characters):
- Sport background 5,000; Bike fit or biomechanics 5,000; Anything else the coach should know 5,000 (lines 29, 160-162)
- Typical week now 600; Anything else about training 600; Injuries note 600 (lines 66, 75, 104)
- Indoor trainer 300; Power source 300 (42-43)
- Per bike: name 80, notes 300, fit numbers 5,000 (50-53)
- Per other activity: name 60, notes 300 (81-82)
- Per injury: area 80, notes 300 (94-96)
- Per goal: target 120, "in your words" 500 (119, 122)

Choices already: training days (7 tick boxes) and long day; solo/group/mixed; structured/unstructured/mixed; intensity mix; indoor ERG yes/no; power meter yes/no; injury current/past; goal type and figure-goal measure (a fixed list) with a number target; coach settings (input level, detail, encouragement).

Not capped: number of bikes, injuries, other activities, goals; each bike's fit numbers (5,000 each).

## (b) What goes into every coach call (read: _package.py:44-52, 103-152, 156-170)
- The whole profile, as JSON, in the "athlete" part (cached, so it is cheap unless it changes). Plus coach settings, figures in force, ride settings.
- Realistic size: about 400-800 tokens for a filled-in profile (inferred from the limits; I did not measure JP's real one). Worst case with all three 5,000-character boxes full is about 3,750 tokens, more with long bike fit pastes.
- Also sent and capped: the last 5 notes' headlines and section titles, and the last 5 question threads (read: _package.py:73-90, _parts.py:19-20). Coach replies are not stored in the profile and do not pile up there.
- Not checked: the length of one chat thread when it is resent. I did not read _chat.py in full.
- So nothing in the profile is an ever-growing list, but the lists are uncapped and the three big boxes can each take 5,000 characters.

## (c) Activity types CycloTron understands (read: activities/_store.py:18-33, methods.md:70, 88)
- Stored sports from Garmin: cycling (indoor, virtual, road, gravel, mountain), walking, hiking, running (trail, treadmill), strength training, swimming (lap, open water). Anything else is kept under Garmin's own name.
- Only cycling gets power figures (dataprofile and analysis check sport == cycling). Other sports get heart-rate load (TRIMP) that counts toward load, and the coach reads walks and strength briefly, runs by Garmin's running figures.
- The ride labels (Easy, Steady, Hard, tests) are for rides only (activities/_input.py:12-28).
- "Other activities" in the profile is **not linked** to any of these. "Strength work" there and a stored Garmin strength session are unrelated to the code.

## (d) How the coach uses "Other activities" (read: house.md, methods.md, _plan_part.py)
- Onboarding only asks about them (onboarding.md:26). The plan call builds weeks from training days and riding minutes in the last 6 weeks (house.md:134); it does not read other activities. Strength is mentioned once as a suggestion (methods.md:122, 135).
- The Calendar has plain dated notes (calendar_notes: date, title, note), so strength days could be placed there. Nothing does so now (inferred: no code links profile to notes).
- Yes, a structured entry (activity from a fixed list, times a week, usual days, minutes) would let the code check it: count it against the training days, put it on the Calendar as notes, and give the coach "3 times a week, Mon/Wed/Fri, 40 min" in a fixed shape (inferred).

## Proposals (need JP's yes; nothing built)
1. **Replace "Other activities" with structured rows (recommended).** Each row: activity from a fixed list, times a week (1-7), usual days (tick boxes, optional), minutes (10-240), note (up to 100). Fixed list taken from what CycloTron stores: Strength or bodyweight, Walking, Hiking, Running, Swimming, Other (with a 40-character name). Cost: about 25-30 tokens per row, so about the same as today's free text. Cap: 6 rows.
2. **Merge duplicate free-text boxes (recommended).** "Your typical week now", "Anything else about how you like to train" and "Anything else the coach should know" overlap. Keep one note box of 600 characters and drop the other two; fold the old text into it. Saves a few hundred tokens for full profiles.
3. **Cap what is uncapped:** 5 bikes, 8 injuries, 5 goals, bike fit numbers 1,000 characters (now 5,000), sport background and bike fit boxes 2,000 (now 5,000). Cap on the form and in the models, so the coach's Accept cards obey it too.
4. **Turn into choices only where the answer is a short set:** indoor trainer (smart trainer, rollers, none, other) and power source (trainer, power pedals, none, other), with a short "other" box. Small saving, easier for the code to read.
5. **Keep as free text:** background, injury notes, goal words, notes. These are what a person says in their own words.
6. **Later, not now:** place the structured sessions on the Calendar as notes, and have the plan check them against training days. Separate task.

Migration for 1-4: raise SCHEMA_VERSION (athletes/_profile_models.py:13), add a conversion in athletes/migrations that keeps the old name and note as the new row's activity "Other" and note, trims over-long text with a warning on the profile page (nothing silently lost: the old version stays in athletes_coach_profiles), update the form (web/_profile.py, settings/profile.html), the coach's profile-action shape (house.md:35) and the onboarding wording. Existing tests in athletes and web need updating. About one build slice.

Token effect overall: roughly neutral to slightly lower (about 100-400 fewer on a full profile; the structured rows cost about as much as the text they replace). The profile is in the cached part, so the cost only changes when it is edited.
