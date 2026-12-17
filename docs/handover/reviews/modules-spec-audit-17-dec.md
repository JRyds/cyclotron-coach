# Audit of coaching-modules-spec.md (17 Dec 2026)

Checked every rule against its source and the app's data on `claude/project-thread-rtr81y`. 14 problems.

## Gaps that would make the coach plan badly
1. **Volume start point lost.** P1.1 makes the athlete's stated time the ceiling but nothing ramps up to it. A rider who rides 2 h a week and says they have 10 h gets 10 h in week 1. The 4-week start point from the earlier draft was dropped. Fix: weekly volume starts at the 4-week average and grows by Nuuttila's readiness-gated steps (S31: volume +5% when markers normal, -25% when not) up to the stated time.
2. **Long ride has no step size.** E1.1/E4.2 say "grows each block" with no amount: the same flaw JP flagged for intervals. Fix: same readiness-gated ~5% step (S31).
3. **P1.4 and P1.5 contradict.** P1.4 allows raising repeats or target; P1.5 only defines a 5% time-in-zone step. Step sizes for repeats and power target are undefined. Fix: one progression variable only: time in zone (repeats and length are how the time is arranged); target power changes only through FTP (T1).
4. **Targets rest on FTP.** If FTP is wrong (JP's own case, ftp_check), every target and the HR-at-power comparison is off. Fix: no effort progression while `plan.ftp_check.on`; the coach suggests the FTP fix first.
5. **HR comparison is only valid like for like.** Needs the same power, indoor vs outdoor, similar heat; HR lags in short efforts; riders without a chest strap. Fix: compare only same-kind sessions at the same target, same setting (indoor/outdoor); if no HR, fall back to completion + RPE and say so.
6. **"Completed as planned" partly missing in the app.** `science/_execution.py` scores time in target for non-ERG steps, gives completion for ERG only when steps are timed, and gives nothing when a workout repeats steps. Fix: define "completed" as execution score at or above a level, or ERG completion; workouts with repeats need the step count fixed first.
7. **"Session of the same kind" is undefined.** No classification of key sessions exists. Fix: kinds from the plan card's own label (threshold/moderate, VO2 max, long ride) stored with the planned session.
8. **Phases missing.** methods.md has base/build phases and "move to build when decoupling < 5%" (lines 128, 139), but P1 never says when hard sessions start. A beginner could get 2 hard sessions in week 1. Fix: P1 rule: hard sessions only after base criterion (decoupling under 5% on long steady rides, already in methods) or after N base weeks (N needs a source).
9. **Moderate session undefined in our zones.** "About threshold, sweet spot-like" has no % FTP or Power zone; Rønnestad used ~85% HRmax. Fix: define in the app's power zones from a source, or by HR (S16 gives ~85% HRmax).

## Conflicts between rules
10. **Brevet ladder vs own time.** A 200 km ride won't fit a 5 h day. E2.1 has no gap handling. Fix: P1.10 gap flag applies to brevet ladder too.
11. **Multi-day blocks vs training days.** E3.1 asks for up to 7 back-to-back days; the athlete may ride 3 days a week. Fix: block length = consecutive days the athlete can ride (holidays from step 4 included), and the gap flag if shorter than the event.
12. **Easier week vs holds, days away and taper.** Not defined how the 4-week count restarts after a held week, a holiday or the taper. Fix: count resets after each easier week, holiday or break; taper replaces the easier week when they overlap.

## Coverage
13. **Methods lines not checked into modules.** The module table maps line ranges but I did not check every methods.md and house.md line lands in exactly one module. Fix: CI check that every line of the old files appears in exactly one module before the old file is deleted.
14. **Only the main goal is used.** Second and third goals (onboarding allows 3) are ignored. Fix: secondary event goals load their event module only when within the plan window, and never override the main goal's rules.

## Source quality notes
- Several key sources are running (Nuuttila S31, Fokkema S25) or professionals (Sargent S12); Rønnestad 2025 (S16) was not randomised. Marked as such.
- Most papers were read through a summarising fetch tool; numbers that become code rules should be re-read in the paper before the build.
