# Task d: collect and fix JP's display issues (one bundled release)

Read `docs/gemini/rules.md` first and follow it, especially rules 8 to 11 and 13 to 19.

## How it works
1. JP reports display issues as he uses the app at http://192.168.1.30:8743/. Keep a numbered list of them in
   `docs/gemini/display-issues.md` (date, page, what JP said, your plan, status). Commit it as you go.
2. For each issue, decide:
   - **A fix** (something looks broken, differs from v1's page, or doesn't do what it says): plan it.
   - **A change** (shows something new, removes something, changes how a page works): write it as a proposal with
     your recommendation. It waits for JP's yes.
3. Don't build while JP is still testing. When he says he's done, send him the whole list in one message: fixes
   you'll make, and proposals with a recommendation each. Build only once he has agreed the list.
4. Find the cause first. Compare the v2 template (`cyclotron/web/templates/`) and `style.css` with v1's equivalent
   page (sibling `CycloTron` repo, `origin/main`: `app/templates/`, `app/static/style.css`). Fix by taking v1's
   markup and styles, not by inventing new ones. Put any new CSS at the end of `style.css` with a comment.
5. Work on branch `gemini/display-fixes`. Add or update a test in `cyclotron/web/tests/` for each fix. Run the checks
   in rule 14 and click through every changed page as in rule 16, phone-sized and laptop-sized.
6. Push `gemini/display-fixes` (one fix per commit) and mark it ready in `docs/HANDOFF.md`. Claude reviews and
   ships it as one bundled release after Tuesday; don't merge it yourself.
7. Report: `docs/reports/display-fixes.md`. Reply to JP in a few lines: what is fixed (numbered) and that it ships
   after Claude's review.

## Useful places
- Pages: `cyclotron/web/` (one file per page; `_common.py` has shared filters), templates in `templates/`.
- What each page should show: `docs/d4/screens.md`.
- How 2.0 to 2.0.4 went and what was agreed: `git log` on `claude/project-thread-rtr81y`.
