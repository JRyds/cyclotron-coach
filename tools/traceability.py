"""Generate the annex part of docs/d3/traceability.md: every D2 annex Part B, C, D and E row -> module -> test.

Run: python tools/traceability.py docs/d2/v1-rules-carried.md
"""
import re, sys
annex = open(sys.argv[1]).read()
out = []
T = lambda m, t: f"`cyclotron/{m}/tests/{t}`"

# v1 file -> (v2 module, release, v2 test file, ported v1 test file or '')
F = {
 "timeline.py": ("science", "2.0", "test_timeline.py", "test_timeline.py"),
 "metrics.py": ("science", "2.0", "test_metrics.py", "test_metrics.py"),
 "zones.py": ("science", "2.0", "test_zones.py", "test_zones.py"),
 "load.py": ("science", "2.0", "test_load.py", "test_load.py"),
 "ride_parts.py": ("science", "2.0", "test_ride_parts.py", "test_ride_parts.py"),
 "steady_blocks.py": ("science", "2.0", "test_steady_blocks.py", "test_steady_blocks.py"),
 "sections.py": ("science", "2.0", "test_sections.py", "test_sections.py"),
 "execution.py": ("science", "2.0", "test_execution.py", "test_processing.py"),
 "vo2max.py": ("science", "2.0", "test_vo2max.py", "test_vo2max.py"),
 "display.py": ("science", "2.0", "test_rounding.py", "test_display.py"),
 "fit_reader.py": ("fit", "2.0", "test_read.py", "test_fit_tables.py"),
 "fit_schema.py": ("fit", "2.0", "test_read.py", "test_fit_tables.py"),
 "fit_store.py": ("activities", "2.0", "test_store.py", "test_fit_tables.py"),
 "processing.py": ("analysis", "2.0", "test_process.py", "test_processing.py"),
 "activity_store.py": ("analysis", "2.0", "test_stored_fields.py", "test_activity_store.py"),
 "coach_timeline.py": ("analysis", "2.0", "test_timeline_sections.py", "test_sections.py"),
 "tag_check.py": ("analysis", "2.0", "test_tag_check.py", "test_tag_check.py"),
 "garmin_figures.py": ("activities", "2.0", "test_garmin_figures.py", "test_activity_store.py"),
 "activity_log.py": ("activities", "2.0", "test_input.py", "test_activity_log.py"),
 "trends.py": ("trends", "2.0", "test_trends.py", "test_trends.py"),
 "progress.py": ("trends", "2.0", "test_progress.py", "test_progress.py"),
 "intensity.py": ("trends", "2.0", "test_intensity.py", "test_intensity.py"),
 "data_profile.py": ("dataprofile", "2.0", "test_profile.py", "test_coach_notes.py"),
 "athlete_profile.py": ("athletes", "2.0", "test_values.py", "test_ftp_and_hr.py"),
 "ftp.py": ("athletes", "2.0", "test_values.py", "test_ftp_and_hr.py"),
 "profile.py": ("athletes", "2.0", "test_coach_profile.py", "test_profile.py"),
 "profile_models.py": ("athletes", "2.0", "test_coach_profile.py", "test_profile.py"),
 "suggestions.py": ("suggestions", "2.1", "test_suggestions.py", "test_ftp_and_hr.py"),
 "flags.py": ("flags", "2.1", "test_flags.py", "test_flags.py"),
 "coach_api.py": ("coach", "2.0", "test_calls.py", "test_coach_api.py"),
 "coach_messages.py": ("coach", "2.0", "test_package.py", "test_coach_notes.py"),
 "coach_notes.py": ("coach", "2.0", "test_reply_checks.py", "test_coach_notes.py"),
 "coach_package.py": ("coach", "2.0", "test_package.py", "test_coach_notes.py"),
 "onboarding.py": ("coach", "2.0", "test_onboarding.py", "test_onboarding.py"),
 "workouts.py": ("plan", "2.2", "test_workouts.py", "test_workouts.py"),
 "plan.py": ("plan", "2.2", "test_matching.py", "test_plan.py"),
 "calendar_view.py": ("web", "2.2", "test_pages.py", "test_calendar.py"),
 "connect_delivery.py": ("connect", "2.3", "test_delivery.py", "test_connect_delivery.py"),
 "workout_fit.py": ("connect", "2.3", "test_workout_fit.py", "test_connect_delivery.py"),
 "sync.py": ("sync", "2.0", "test_sync.py", "test_sync.py"),
 "config.py": ("sync", "2.0", "test_sync.py", "test_sync.py"),
 "backup.py": ("platform", "2.0", "test_backup.py", "test_backup.py"),
 "db.py": ("platform", "2.0", "test_db.py", ""),
 "security.py": ("accounts", "2.0", "test_passwords.py", "test_security.py"),
 "web.py": ("web", "2.0", "test_pages.py", "test_main.py"),
 "views.py": ("web", "2.0", "test_pages.py", "test_main.py"),
 "cards.py": ("web", "2.0", "test_home.py", "test_card_pages.py"),
 "card_training.py": ("web", "2.0", "test_home.py", "test_card_pages.py"),
 "card_health.py": ("web", "not built (JP, 10 Dec: C.18 left out)", "test_home.py", "test_card_pages.py"),
 "card_pages.py": ("web", "2.0", "test_home.py", "test_card_pages.py"),
 "card_parts.py": ("web", "2.0", "test_home.py", "test_card_pages.py"),
 "activity_page.py": ("web", "2.0", "test_activity_page.py", "test_activity_page.py"),
 "activity_data.py": ("web", "not built (JP, 10 Dec: C.18 left out)", "test_activity_page.py", "test_activity_page.py"),
 "activity_format.py": ("web", "2.0", "test_activity_page.py", "test_activity_page.py"),
 "activity_zones.py": ("web", "2.0", "test_activity_page.py", "test_activity_page.py"),
 "sport_display.py": ("web", "not built (JP, 10 Dec: C.18 left out)", "test_activity_page.py", "test_activity_page.py"),
 "icons.py": ("web", "2.0", "test_pages.py", ""),
 "maps.py": ("web", "not built (brief: maps stay in Garmin)", "", "test_maps.py"),
 "report_chart.py": ("web", "2.0", "test_home.py", ""),
 "routes/accounts.py": ("accounts", "2.0", "test_accounts.py", "test_main.py"),
 "routes/calendar.py": ("plan", "2.2", "test_matching.py", "test_calendar.py"),
 "routes/pages.py": ("activities", "2.0", "test_input.py", "test_activity_log.py"),
 "routes/profile.py": ("athletes", "2.0", "test_values.py", "test_profile.py"),
 "routes/settings.py": ("athletes", "2.0", "test_values.py", "test_ftp_and_hr.py"),
 "routes/workouts.py": ("plan", "2.2", "test_workouts.py", "test_workout_pages.py"),
 "tools/effort_sweep.py": ("coach", "2.0", "test_calls.py", ""),
 "tools/fit_profile.py": ("fit", "2.0", "test_read.py", ""),
 "tools/fit_schema.py": ("fit", "replaced: FIT parts only (JP, 10 Dec)", "", ""),
 "migrations/0002_new_data_model.py": ("platform", "2.0", "test_migrations.py", "test_migration_0002.py"),
 "migrations/__init__.py": ("platform", "2.0", "test_migrations.py", "test_migrations.py"),
}

def test_cell(m, t, v1):
    s = T(m, t) if t else "none"
    if v1:
        s += f", ports v1 `tests/{v1}`"
    return s

# Part C area -> list of v1 files used for module mapping (first file wins for module; override per row below)
C_AREA = {
 "C.1": ("fit / analysis", "2.0", "cyclotron/fit/tests/test_read.py; cyclotron/science/tests/test_timeline.py; cyclotron/analysis/tests/test_process.py", "test_timeline.py, test_fit_tables.py, test_processing.py"),
 "C.2": ("science / analysis", "2.0", "cyclotron/science/tests/test_metrics.py; cyclotron/analysis/tests/test_stored_fields.py", "test_metrics.py, test_activity_store.py"),
 "C.3": ("science", "2.0", "cyclotron/science/tests/test_zones.py", "test_zones.py"),
 "C.4": ("science / trends", "2.0", "cyclotron/science/tests/test_load.py; cyclotron/trends/tests/test_trends.py", "test_load.py, test_trends.py"),
 "C.5": ("science / analysis", "2.0", "cyclotron/science/tests/test_ride_parts.py", "test_ride_parts.py"),
 "C.6": ("science", "2.0", "cyclotron/science/tests/test_steady_blocks.py", "test_steady_blocks.py"),
 "C.7": ("science / analysis", "2.0", "cyclotron/science/tests/test_sections.py; cyclotron/analysis/tests/test_timeline_sections.py", "test_sections.py"),
 "C.8": ("science / analysis", "2.0", "cyclotron/science/tests/test_execution.py", "test_processing.py"),
 "C.9": ("athletes / activities", "2.0 (test labels 2.1)", "cyclotron/athletes/tests/test_values.py; cyclotron/activities/tests/test_input.py", "test_ftp_and_hr.py, test_activity_log.py"),
 "C.10": ("suggestions", "2.1", "cyclotron/suggestions/tests/test_suggestions.py", "test_ftp_and_hr.py"),
 "C.11": ("trends / analysis (tag check)", "2.0", "cyclotron/trends/tests/test_trends.py; test_progress.py; test_intensity.py; cyclotron/analysis/tests/test_tag_check.py", "test_trends.py, test_progress.py, test_intensity.py, test_tag_check.py, test_vo2max.py"),
 "C.12": ("dataprofile", "2.0", "cyclotron/dataprofile/tests/test_profile.py", "test_coach_notes.py (profile parts)"),
 "C.13": ("flags", "2.1", "cyclotron/flags/tests/test_flags.py", "test_flags.py"),
 "C.14": ("coach", "2.0", "cyclotron/coach/tests/test_package.py", "test_coach_notes.py"),
 "C.15": ("coach", "2.0", "cyclotron/coach/tests/test_reply_checks.py", "test_coach_notes.py"),
 "C.16": ("athletes / coach", "2.0", "cyclotron/athletes/tests/test_coach_profile.py; cyclotron/coach/tests/test_onboarding.py", "test_profile.py, test_onboarding.py"),
 "C.17": ("plan / connect", "2.2 / 2.3", "cyclotron/plan/tests/test_workouts.py; cyclotron/connect/tests/test_delivery.py", "test_workouts.py, test_connect_delivery.py"),
 "C.18": ("web", "not built (JP, 10 Dec)", "cyclotron/web/tests/test_activity_page.py if kept", "test_activity_page.py"),
 "C.19": ("coach (Coaching methods text)", "2.0", "cyclotron/coach/tests/test_prompt.py (text carried; forbidden wording absent)", ""),
}

OVR = {
 "C.9.3": ("suggestions / athletes", "2.1", "cyclotron/suggestions/tests/test_test_labels.py", "test_ftp_and_hr.py"),
 "C.9.4": ("athletes", "2.0", "cyclotron/athletes/tests/test_values.py", "test_ftp_and_hr.py"),
 "C.9.6": ("suggestions", "2.1", "cyclotron/suggestions/tests/test_suggestions.py", "test_ftp_and_hr.py"),
 "C.9.7": ("activities", "2.0", "cyclotron/activities/tests/test_input.py", "test_activity_log.py"),
 "C.9.8": ("activities", "2.0", "cyclotron/activities/tests/test_input.py", "test_activity_log.py"),
 "C.9.9": ("activities", "2.0", "cyclotron/activities/tests/test_input.py", "test_activity_log.py"),
 "C.11.1": ("trends", "2.0", "cyclotron/trends/tests/test_progress.py", "test_progress.py"),
 "C.11.2": ("trends", "2.0", "cyclotron/trends/tests/test_progress.py", "test_progress.py"),
 "C.11.3": ("trends", "2.0", "cyclotron/trends/tests/test_trends.py", "test_trends.py"),
 "C.11.4": ("trends", "2.0", "cyclotron/trends/tests/test_markers.py", "test_trends.py"),
 "C.11.5": ("trends", "2.0", "cyclotron/trends/tests/test_markers.py", "test_trends.py"),
 "C.11.6": ("trends", "2.0", "cyclotron/trends/tests/test_breaks.py", "test_trends.py"),
 "C.11.7": ("trends / analysis", "2.0", "cyclotron/trends/tests/test_intensity.py; cyclotron/analysis/tests/test_tag_check.py", "test_intensity.py, test_tag_check.py"),
 "C.11.8": ("dataprofile / science", "2.0", "cyclotron/science/tests/test_vo2max.py; cyclotron/dataprofile/tests/test_profile.py", "test_vo2max.py"),
 "C.16.6": ("coach", "2.0", "cyclotron/coach/tests/test_onboarding.py", "test_onboarding.py"),
 "C.17.1": ("plan", "2.2", "cyclotron/plan/tests/test_workouts.py", "test_workouts.py"),
 "C.17.2": ("plan", "2.2", "cyclotron/plan/tests/test_workouts.py", "test_workouts.py"),
 "C.17.3": ("connect", "2.3", "cyclotron/connect/tests/test_delivery.py", "test_connect_delivery.py"),
 "C.17.4": ("connect", "2.3", "cyclotron/connect/tests/test_workout_fit.py", "test_connect_delivery.py"),
}
# ---- Part B
out.append("## Annex Part B: deliberate changes\n\n| Row | Change | Module | Release | Test that proves it |\n| --- | --- | --- | --- | --- |")
B = {1:("science","test_metrics.py: NP from 30 s, pauses"),2:("science / analysis","test_load.py: 7-day resting HR, 3 readings, locked"),3:("science","test_metrics.py: one 21-duration list"),
4:("athletes / analysis","test_values.py: 2-point CP; analysis test_cp.py: 3/7/12 test and CP from rides"),5:("science","test_ride_parts.py (v1 detectors) + test_efforts_cp.py (maximal, sustained, matches)"),
6:("science / analysis","test_metrics.py (whole ride) + test_aerobic_blocks.py (per block)"),7:("coach","test_conversation.py: reply after note"),8:("coach / web","test_conversation.py: no call without Get coaching"),
9:("coach","test_conversation.py: label asked first, pre-filled"),10:("coach","test_calls.py: credit refusal pauses, no cap"),11:("garmin / health","garmin test_fetch.py: estimates never requested or stored typed"),
12:("trends / web","test_progress.py: estimated FTP labelled from rides"),13:("web / athletes / coach","athletes test_values.py: form limits; coach test_onboarding.py: chat has no figures"),
14:("trends","test_trends.py: Home and TRIMP share one 7-day resting HR"),15:("science / trends","test_load.py: 42/7 model"),16:("health / trends / coach","coach test_package.py: 14 mornings incl. overnight HR, breathing, steps against usual"),
17:("coach","test_prompt.py: no 'Garmin Z2'; fitness/fatigue/form wording"),18:("analysis","test_tag_check.py: rides before 3 Dec 2026 checked"),
19:("coach / dataprofile","coach test_package.py: whole data profile sent every call")}
for line in annex.split("\n## Part C")[0].split("\n"):
    m = re.match(r"\| (\d+) \| ([^|]+) \|", line)
    if m and "## Part B" in annex.split(line)[0]:
        n = int(m.group(1)); mod, test = B[n]
        rel = "2.0"
        out.append(f"| B.{n} | {m.group(2).strip()} | {mod} | {rel} | `{mod.split(' ')[0]}` tests: {test} |")

# ---- Part C
partC = annex.split("## Part C. Rules by area")[1].split("## Part D")[0]
out.append("\n## Annex Part C: rules by area\n\nEach area's rules are tested in the files named; ported v1 tests run unchanged in meaning (v1's assertions, v2's function names).\n\n| Rule | Rule (first words) | Module | Release | Test that proves it | Ports v1 tests |\n| --- | --- | --- | --- | --- | --- |")
for sec in re.split(r"\n### ", partC)[1:]:
    head = sec.split("\n")[0]; key = head.split(" ")[0]
    mod, rel, tests, v1 = C_AREA[key]
    items = re.findall(r"^(\d+)\. (.+)$", sec, re.M)
    if not items:
        first = " ".join(sec.split("\n")[1:]).strip()[:90]
        out.append(f"| {key} | {first}... | {mod} | {rel} | {tests} | {v1} |")
    for n, text in items:
        text = re.sub(r"[|`*]", "", text)[:90]
        mod2, rel2, tests2, v12 = OVR.get(f"{key}.{n}", (mod, rel, tests, v1))
        out.append(f"| {key}.{n} | {text}... | {mod2} | {rel2} | {tests2} | {v12} |")

# ---- Part D
partD = annex.split("## Part D. Every named constant")[1].split("## Part E")[0]
out.append("\n## Annex Part D: every named constant\n\nEvery constant below is checked by `tests/test_annex_constants.py`: it reads this annex's Part D and asserts that the v2 module's constant of the same name has the same value, unless the row's Release column says the constant is not carried. The behaviour that uses each constant is tested by the module test named.\n\n| v1 file | Line | Name | Module | Release | Behaviour test |\n| --- | --- | --- | --- | --- | --- |")
count = 0
for sec in re.split(r"\n### ", partD)[1:]:
    fname = re.match(r"`([^`]+)`", sec).group(1)
    if fname == "migrations/":
        for line in sec.split("\n"):
            if line.startswith("- `"):
                rule = re.search(r"`([^`]+\.sql)`: (.*)", line)
                mod = "flags" if "flag rule" in line else "analysis"
                rel = "2.1" if mod == "flags" else "2.0"
                t = T(mod, "test_flags.py") if mod == "flags" else T("science", "test_steady_blocks.py")
                out.append(f"| {rule.group(1)} | - | {re.sub('[|`]','',rule.group(2))[:70]} | {mod} | {rel} | {t} |"); count += 1
        continue
    mod, rel, t, v1 = F[fname]
    for line in sec.split("\n"):
        m = re.match(r"\| (\d+) \| `([^`]+)` \|", line)
        if m:
            out.append(f"| {fname} | {m.group(1)} | `{m.group(2)}` | {mod} | {rel} | {test_cell(mod, t, v1) if t else 'none'} |"); count += 1

# ---- Part E
partE = annex.split("## Part E.")[1]
out.append("\n## Annex Part E: edge cases\n\nEach edge case gets its own named test in the file given, as Part A asks.\n\n| Case | Area | Module | Release | Test that proves it |\n| --- | --- | --- | --- | --- |")
E = {1:("science","science/tests/test_timeline.py"),2:("fit","fit/tests/test_read.py"),3:("analysis","analysis/tests/test_process.py"),4:("science","science/tests/test_metrics.py"),
5:("science","science/tests/test_zones.py"),6:("web","web/tests/test_activity_page.py"),7:("science","science/tests/test_load.py"),8:("science","science/tests/test_ride_parts.py"),
9:("science","science/tests/test_steady_blocks.py"),10:("science / analysis","science/tests/test_sections.py"),11:("science","science/tests/test_execution.py"),12:("dataprofile","dataprofile/tests/test_profile.py"),
13:("trends","trends/tests/test_progress.py"),14:("trends","trends/tests/test_trends.py"),15:("analysis","analysis/tests/test_tag_check.py"),16:("suggestions","suggestions/tests/test_suggestions.py"),
17:("flags","flags/tests/test_flags.py"),18:("athletes","athletes/tests/test_values.py"),19:("analysis","analysis/tests/test_stored_fields.py"),20:("coach","coach/tests/test_package.py"),
21:("coach","coach/tests/test_reply_checks.py"),22:("athletes","athletes/tests/test_coach_profile.py"),23:("coach / athletes","coach/tests/test_onboarding.py; athletes/tests/test_values.py"),24:("plan","plan/tests/test_workouts.py"),
25:("plan","plan/tests/test_matching.py"),26:("connect","connect/tests/test_delivery.py"),27:("garmin / sync / activities","garmin/tests/test_fetch.py; activities/tests/test_sport_map.py"),28:("athletes / activities","athletes/tests/test_values.py; activities/tests/test_input.py"),
29:("coach","coach/tests/test_prompt.py"),30:("web","web/tests/test_home.py (C.18 items not built, JP 10 Dec)")}
REL = {"suggestions":"2.1","flags":"2.1","plan":"2.2","connect":"2.3"}
for n, title in re.findall(r"^(\d+)\. \*\*([^*]+)\*\*", partE, re.M):
    mod, t = E[int(n)]
    out.append(f"| E.{n} | {title} | {mod} | {REL.get(mod,'2.0')} | `cyclotron/{t}` |")

print("\n".join(out))
print(f"\n<!-- Part D rows: {count} -->", file=sys.stderr)
