# Review prompt for Antigravity (D2 sports science reference)

Paste everything below the line into Antigravity, with `sports-science-reference.md` and `coaching-methods.md` in this folder (docs/d2).

---

You are reviewing two files for CycloTron Coach, a self-hosted cycling coaching app for two riders. Garmin records the rides; the app reads the FIT files, computes its own figures and an AI coach writes notes. Garmin's own estimates (FTP, max HR, VO2 max, Training Status and the like) are never used. The app is a home project for two people: keep every suggestion in proportion.

Files:
- `sports-science-reference.md`: the formulas and methods the app will compute, each with a source and a grade (Research, Method owner, Coaching practice, Unknown).
- `coaching-methods.md`: the text the AI coach is sent on every call, built only from the reference.

Project rules the files must meet: every claim has a source that was actually opened; nothing unchecked is presented as fact; no number, threshold or name is invented to fill a gap; unknowns are marked Unknown.

Please do this, and only this:

1. Open every linked source and check that each number, formula and quotation in the reference matches it. Pay most attention to: the NP steps, the TSS formula, Banister's TRIMP constants (men 0.64 and 1.92, women 0.86 and 1.67), the CTL/ATL formula and its 42/7-day constants, Coggan's power levels, Garmin's HR zone percentages, the ClimbPro rule (500 m, 3%, scores 1,500 / 3,500 / 8,000) and categories, the FTP test factors (95%, 90%, 75%), and the taper figures.
2. Flag any number or rule in either file that has no source, or whose grade is wrong (for example coaching practice labelled as research).
3. Check that `coaching-methods.md` says nothing the reference does not support.
4. Check the recommendations marked as choices (timer time for TSS; fitness, fatigue and form on TRIMP; a 7-day resting HR average with at least 3 readings; best-effort durations). Say if a published source contradicts any of them.
5. Try to close these Open points with a published source, and give the link if you find one: Garmin's default %FTP power zones; a rule for rejecting heart-rate sensor spikes when reading max HR; how pauses are handled inside NP's 30-second rolling average.
6. Flag anything that is over-built for a two-person home app.

Answer as one numbered list. For each item: the section, the claim as written, your verdict (correct / wrong / unsourced / wrong grade), and the fix with its source link. Do not rewrite the files and do not add new methods that were not asked for.
