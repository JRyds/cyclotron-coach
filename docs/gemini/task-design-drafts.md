# Task 5: design drafts for JP (docs only, live branch)

Read `docs/gemini/rules.md` first. Nothing here is built; each draft goes to JP as a short numbered list for his
corrections, and to Claude for review. Write each to `docs/drafts/` and push.

1. **Weekly summary package** (2.1): D3 says it is a `coach` thread kind but its package was never specified. Draft
   what it holds, from the stored per-ride bundles and `trends` (D3 section 7.2 lists the ride package parts). Mark
   every choice that needs JP.
2. **Zone check route** (2.1): D3 says it reads Garmin's HR zones through `garmin`. Check whether the Garmin
   Personal API (`garmin-connect-personal-api-python`, read-only) exposes HR zones at all. If not, list the options
   (for example: python-garminconnect for this one read, or keep the existing copy-to-Garmin prompt in Settings >
   Your numbers) with a recommendation. Dropping the check is a scope cut for JP.
3. **Calendar screens** (2.2): one page-by-page list (fields and actions only, no mock-ups), each page taken from
   v1's final calendar pages (`app/templates/` calendar templates, `app/static/calendar.js`) per rule 11, adapted to
   D3 section 10 (`calendar` sessions with versions, coach proposals through Accept/Decline cards). Mark what differs
   from v1 and why. JP signs this off before any 2.2 code.
