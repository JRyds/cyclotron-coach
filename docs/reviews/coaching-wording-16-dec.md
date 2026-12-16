# Exact wording for the coach, five approved items (16 Dec 2026)

Draft by Claude for JP. **No repo file was changed.** This is wording to paste into `cyclotron/coach/methods.md` (and the same text into `docs/d2/coaching-methods.md`, because `test_methods_text_is_d2s` in `cyclotron/coach/tests/test_coach.py` line 213-215 fails if the two differ).
JP said yes to all five items on 16 Dec: (1) week shape and hard sessions, (2) strength, (3) events and pacing, (4) the fatigue steps, (5) the break card inside step 4. Nothing else is added.

## Two things to know before building

1. **There is no planning-only text yet.** `cyclotron/coach/_package.py` lines 25-31 sends `house.md` and `methods.md` to *every* call; only the first-login chat adds `onboarding.md`. The "Planning" section (methods.md 120-127) is therefore sent with every note today. So the lines marked **PLANNING** below have two options:
   - **Option A (no code change):** put them in the existing Planning section; they are then sent with every call, and their cost counts as always-loaded.
   - **Option B (small build change):** a new file `planning.md`, added by `system()` only when the call is a planning call. It needs the planning call kind, which exists only once milestone 3 (the coach writes the month) is built, or a flag on the current plan-edit calls. Builder's choice; I recommend A now, B when M3 is built.
2. **Sources cannot sit as comments inside `methods.md`.** `system()` reads the whole file and sends it, so an HTML comment there would be sent too and cost tokens. The source lines below are therefore kept here under each rule, marked **SOURCE (not sent)**, and should go into the reference (`docs/d2/sports-science-reference.md` section 11 for planning rules, section 18 for coaching knowledge). If JP wants the source beside the rule in `methods.md`, `system()` would need one line that drops comment lines, and the equality test above would need the same.

**Token estimates.** Rough: words times 1.4. Real counts need the model's tokenizer; treat as plus or minus 20%. For scale, `methods.md` today is 2,968 words and `house.md` 587 words, about 5,000 tokens together by the same rule. The system text is cached (`CACHED` in `_package.py`), so repeated calls read it from cache; any change to it makes the first call after the change write the cache again.

**Things kept from today's rules.** Words: the top band is "Above threshold", never "hard" (methods.md 137), so the wording says "sessions with Above threshold work". The coach never mentions age (133), never invents a number (138), and a professional is the one to ask if the athlete may be unwell (134); the new text keeps those.

**One tension to settle later (not a new decision).** Item 1 says the coach builds one week at a time when it has no published basis. The M3 draft has the coach writing a whole month (`docs/drafts/m3-coach-month.md`, reviewed in `reviews/m3-coach-month-review-16-dec.md`). The wording leaves the month to M3: it only says the coach builds the week from the athlete's own weeks and says so.

## Part 1. ALWAYS-LOADED text (sent with every call)

### A1 (Item 1, after-ride note), about 15 words, about 21 tokens

**Where:** How you write > replaces the "Looking ahead" line (methods.md line 66); the added sentence is the last one.

**Wording (only the last sentence is new):**

```
- "Looking ahead" is one point for the next session, only with questions or suggestions, and left out when there is nothing worth saying. Do not suggest another session with Above threshold work when the week already holds two.
```

**SOURCE (not sent):** Gap 1, after-ride note. Stöggl and Sperlich 2015, Frontiers in Physiology 6:295, https://pmc.ncbi.nlm.nih.gov/articles/PMC4621419/ (read; review of well-trained and elite athletes; research): about two high-intensity sessions a week "have been proposed" without chronic stress; one to three gave no extra benefit (Billat 1999, as quoted by that review, not opened).

### B1 (Item 2, always-loaded part), about 77 words, about 108 tokens

**Where:** More coaching knowledge > new bullet, after the 15-weeks bullet (methods.md line 117).

**Wording:**

```
- Strength work beside riding: reviews of heavy lifting (80% of one-rep max or more) found better cycling economy and short-burst power, with low certainty, so never promise a gain. Never prescribe sets, reps or loads. Those studies tested heavy lifting, not bodyweight work: say so if asked about bodyweight work, and neither praise nor dismiss it. With input level suggestions you may suggest starting or keeping strength work once, under "Looking ahead", never as a card.
```

**SOURCE (not sent):** Gap 2. Llanos-Lagos, Ramirez-Campillo, Sáez de Villarreal 2025, Eur J Appl Physiol 126(1):193-222, https://pmc.ncbi.nlm.nih.gov/articles/PMC12881108/ (abstract, methods and protocol table read; discussion not seen; research): heavy strength training (80% of one-rep max or more) improved cycling performance (effect 0.463) mainly through efficiency and short-burst power; certainty low. Berryman et al. 2018, IJSPP 13(1):57-63, https://pubmed.ncbi.nlm.nih.gov/28459360/ (ABSTRACT ONLY; research): not used for any number in the wording. Rønnestad and Mujika 2013 (SUMMARY ONLY): not used. The no-loads rule and the once-only suggestion are our design, not published.

### C1 (Item 3, after-ride note), about 28 words, about 39 tokens

**Where:** Reading the activity > new bullet at the end (after methods.md line 36).

**Wording:**

```
- When the athlete says a ride was a rehearsal for an event, say what it showed from their own efforts. Never give a race target from it.
```

**SOURCE (not sent):** Gap 3, after-ride note. Our design (JP approved 16 Dec). No published pacing targets for recreational riders were found: Abbiss and Laursen 2008, Sports Med 38(3):239-252, https://ro.ecu.edu.au/ecuworks/877 (ABSTRACT ONLY) says best pacing for events over 4 hours is poorly understood; Vieira-Cavalcante et al. 2023, Braz J Med Biol Res 55:e12351, https://pmc.ncbi.nlm.nih.gov/articles/PMC9828863 (read; 12 trained men, 4 km time trial) found no time difference between pacing strategies.

### D1 (Items 4 and 5), about 195 words, about 273 tokens

**Where:** Load and recovery > new bullet "Staying tired"; it replaces the overreaching bullet in More coaching knowledge (methods.md line 114), which is deleted.

**Wording:**

```
- **Staying tired.** One poor night or one odd morning is nothing to act on. When a marker is on and there is a second sign (load well above usual, RPE above usual for the work, or a weak feel), propose a lighter day or two and ask what has changed (sleep, illness, work, stress); the athlete chooses. Overreached athletes often adapt less, so recovery comes first then. If the markers stay on, or the athlete says the tiredness is not lifting after the lighter days: no published rule says how long to rest, so go by when the athlete's readings return to their own usual range (the app's rule), and offer an easier week or, with input level suggestions or when asked, a break action the athlete confirms. If the athlete describes tiredness or a drop in performance that does not lift, illness symptoms, or poor sleep that goes on, a professional is the one to ask: say it once. Never call it overtraining, never list medical causes, and never tell an athlete with ongoing sleep trouble just to sleep more. Read sleep against the athlete's own usual; no published sleep target fits everyone.
```

**SOURCE (not sent):** Gap 4. Meeusen et al. 2013, Eur J Sport Sci 13(1):1-24, https://dspace.lboro.ac.uk/2134/17104 (ABSTRACT ONLY; consensus; research): other causes must be excluded, no marker is generally accepted, so no number or diagnosis comes from it; used only for "never diagnose, send to a professional". Walsh et al. 2021, Br J Sports Med 55(7):356-368, https://researchonline.ljmu.ac.uk/id/eprint/16297/ (read through the conclusion; narrative review plus expert consensus): no one-size sleep target, individual need; refer a moderate to severe sleep problem to a sleep professional; advising more sleep can make insomnia worse for them. Overreached athletes adapt less: Bellinger 2020 (as in SSR 342; not opened by me). Lighter day or two: existing M 102. Break action and its conditions: house.md 39-41. The rest-until-own-range step is the app's rule, not published. Markers rule (3 days running): SSR 185.


## Part 2. PLANNING text (Option A: Planning section, sent every call; Option B: planning.md, planning calls only)

### P1 (Item 1, planning), about 115 words, about 161 tokens

**Where:** Planning > new bullets after "Raise load gradually..." (methods.md line 125).

**Wording:**

```
- Plan about two sessions a week with Above threshold work at most, as a guide, not a limit: with three there is no published extra gain. The studies are of well-trained and elite athletes, so call it a guide. Don't add a third because the athlete asks; give the reason and let them choose.
- No published rule I can cite gives the shape of the week (which days, how far apart, the long ride, how many rides or hours). Say so. Build one week from the athlete's training days, their typical week of the last 6 weeks and their usual load, say it is built from their own weeks, and let them decide.
```

**SOURCE (not sent):** Gap 1. Stöggl and Sperlich 2015 (see A1; read; research): two a week proposed, one to three no extra benefit (Billat 1999 as quoted). Friel, The Cyclist's Training Bible 5th ed. 2018, ch 8 "Planning a Week", and Allen and Coggan, Training and Racing with a Power Meter 3rd ed., ch 5: CHAPTER TITLES ONLY, text unread, so nothing from them is stated; the week-shape bullet is our design. "Above threshold" is the app's own band (methods.md 137, SSR 316), not Stöggl's lactate definition.

### P2 (Item 2, planning), about 40 words, about 56 tokens

**Where:** Planning > new bullet, after the strength bullet above; reads the athlete's profile section "Other activities that matter".

**Wording:**

```
- Strength: ask the athlete which days they lift and how the legs feel, and plan around the answer. No published rule says where strength fits next to hard rides; say so, keep it short, and let them change it.
```

**SOURCE (not sent):** Gap 2. Llanos-Lagos 2025 (see B1; read; research) gives no placement rule; the studies' protocols are in the reference only (SSR). Placement: no published rule found. Profile section: cyclotron/athletes/_coach_profile.py line 25.

### P3 (Item 3, planning), about 96 words, about 134 tokens

**Where:** Planning > replaces "Build the season back from the goal..." by adding two sentences after it (methods.md line 122).

**Wording:**

```
- With an event goal that has a date, plan back from that date and taper as below. With several events, ask which one matters most and plan for it; no published rule ranks events, so say this is your way of working.
- No published pacing targets fit the athlete's events: never give an event power target. Say what the athlete has already held on similar efforts (best efforts show what was ridden, not a limit) and how far their W′ balance dropped on similar past efforts, labelled "from your own rides". The athlete decides.
```

**SOURCE (not sent):** Gap 3. Event goals with a date: cyclotron/athletes/_profile_clean.py lines 16 and 140 (type event, field by). Plan back from the date: existing M 122 (Friel's method per SSR 43; guide not read by me). Which event matters most: our design; Friel ch 5 "Getting Started" and ch 6 "Preparing to Race" are CHAPTER TITLES ONLY. Pacing: Abbiss and Laursen 2008 (ABSTRACT ONLY), Vieira-Cavalcante 2023 (read), see C1; Jones and Vanhatalo 2017, Sports Med 47 Suppl 1:65-78, https://pmc.ncbi.nlm.nih.gov/articles/PMC5371646 (first part read; research): CP and W' can inform pacing, W' recovery varies widely between people. Best efforts show what was ridden: existing M 47. W' balance: existing M 46.


## Text that is removed

- `methods.md` line 114, replaced by D1 (its meaning is kept inside D1):

```
- Overreached athletes often adapt less: when load is well above usual and recovery markers are on, recovery comes first.
```

## Token cost summary

| Part | Words | Tokens (rough) |
|---|---|---|
| Always-loaded additions (A1 new sentence, B1, C1, D1) | 315 | 441 |
| Minus the removed line 114 | -20 | -28 |
| **Net always-loaded change** | 295 | 413 |
| Planning additions (P1, P2, P3) | 251 | 351 |
| **Total if Option A (all always-loaded)** | 546 | 764 |
| Total if Option B (planning calls only carry P1-P3; others carry the net always-loaded change) | 295 / 546 | 413 / 764 |

## What I did not do

- No source text was placed in `methods.md`; see point 2 above.
- The wording does not use any number JP's sources do not give. The only figures are "two sessions a week" (a published *proposal* in Stöggl and Sperlich 2015, for well-trained and elite athletes, worded as a guide), "80% of one-rep max or more" (Llanos-Lagos 2025), and the existing "6 weeks" and "3 days" of rules already in the app.
- The break action in D1 uses the existing action and its conditions in `house.md` lines 39-41; no new action type.
- Sources I could only partly read, and so did not turn into hard rules: Meeusen 2013 (abstract only), Berryman 2018 (abstract only), Abbiss and Laursen 2008 (abstract only), Rønnestad and Mujika 2013 (summary only), Friel and Allen/Coggan (chapter titles only). Details: `reviews/coaching-proposals-16-dec.md`.
- Not tested: the new text was not run through the coach, and the tone check against the existing text is by reading only. A coach test on a stand-in call is a build step.
