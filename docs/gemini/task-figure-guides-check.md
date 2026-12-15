# Task: Figure guides check (read and report only)

JP asked for this on 15 Dec. Do not change any code or template. Your only output is one report file.

1. Run `git fetch origin`. The code to check is on `origin/gemini/display-fixes`. Read it with
   `git show origin/gemini/display-fixes:<path>`; do not switch your working copy off `claude/project-thread-rtr81y`.
2. Read `cyclotron/web/_history_guides.py` and every template that shows guide text in a figure pop-out
   (`_history_body.html`, `_history_pop.html`, `_cards.html`, `home.html`). Also read the code that works out each
   figure (search `cyclotron/trends`, `cyclotron/analysis`, `cyclotron/science`, `cyclotron/health` for it).
3. For every pop-out card, list each sentence that holds a number, a time span or a claim about the body or training.
   For each one give:
   - **Matches the code?** Yes/No, with the file and line that works it out (e.g. "42-day average" -> where 42 is set).
   - **Source:** D2 section (`docs/d2/`) or a real published source you can name. If you cannot find one, write
     `UNSOURCED`. Never invent a source.
   - **Recommendation:** keep, reword (give the new wording, using only what the code does), or remove.
   Known examples to start with: weight "0.5-1 kg normal water changes"; durability "10 kJ/kg ... roughly 1.5-2 hours";
   resting HR "often signals fatigue, poor sleep, or a coming bug"; HRV "a multi-day drop ... can signal stress".
4. Flag any wording that tells the athlete something the app does not actually work out or check (for example a
   promise of a warning the app never gives).
5. Write the report to `docs/reports/figure-guides-check.md`: one table per card, then a short list of all
   UNSOURCED or mismatched lines. Keep it plain and short.
6. Commit only that report on `claude/project-thread-rtr81y` with message
   `docs: figure guides check report [skip ci]`, push it, and tell JP "done".
