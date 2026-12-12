# Proposal: One-stop Activity page (D4 revision for Tuesday review)

Draft by Gemini, 12 Dec 2026 (docs only — nothing built in app code). Updated after JP's visual review of the clickable mockup on 12 Dec 2026.
Markers: **(Y)** what JP asked or agreed on 12 Dec (`docs/reports/m2-m3-drafts.md` §4); **(P)** Gemini proposal or refinement; **unknown** for decisions left open for Claude and JP on Tuesday 15 Dec.
Source layout (rule 11): v1 `JRyds/cyclotron` `origin/main` (`app/templates/activity_page.html`, `_activity_tables.html`, `app/sport_display.py`, `app/activity_page.py`, `app/static/activity.js`, `app/static/sortable.js`).
Checked against: `docs/d4/screens.md`, `docs/d2/v1-rules-carried.md` (Part B, C.18), `docs/d3/technical-design.md`, `cyclotron/activities/_store.py`, `cyclotron/analysis/_process.py`, `cyclotron/analysis/_cycling.py`, `cyclotron/analysis/_stored_fields.py`, `cyclotron/analysis/_session.py`, `cyclotron/web/_activity.py`, `cyclotron/web/templates/activity.html`, and `cyclotron/web/static/style.css` (which already carries all v1 `.route-map`, `.ride-chart-box`, `.tabs`, `.stat-cols`, `.zone-list`, `.curve-box`, and `.device-list` styles).

---

## 1. Purpose and boundary with Garmin Connect

1. **(Y)** Return to JP's original goal of using CycloTron as a **one-stop app for day-to-day ride review** (revising D4's *"Not a ride display (JP: needs more thought)"*, `docs/d4/screens.md:47`), while keeping **Open in Garmin Connect** as a quiet secondary link for device/zone setup and Garmin-only features (Training Readiness, Body Battery, Garmin badges/segments).
2. **(Y)** **Zero Garmin estimates:** keep v2's strict exclusion of Garmin's estimated figures — no Calories burned / Resting / Active / Net calories, no Est. Sweat Loss / Fluid Net, no Training Effect (Primary Benefit, Aerobic/Anaerobic TE, Exercise Load), no Intensity Minutes, and no Body Battery Net Impact. Athlete-logged nutrition (`food_kcal` shown in kJ via `activities.food_kj()` and `drink_ml`) stays where recorded because it is user input, not a Garmin estimate.
3. **(Y)** **Zero new tables or backend schema changes:** verified in `cyclotron/activities/_store.py` and `cyclotron/analysis/_process.py` that `activities_items`, `activities_parts` (`session_json`, `laps_json`, `workout_steps_json`, `climbpro_json`, `device_json`, `time_in_zone_json`, `sets_json`), `activities_streams` (all 1-second numeric FIT columns including GPS, altitude, power, HR, cadence, speed, distance, temperature), and `analysis_bundles` **already store everything this page needs**. This is a pure `web`-layer milestone (with tiny read helpers if needed).
4. **(Y)** **Keep all 5 v1 display-only cuts out (confirmed by JP, 12 Dec):** leave out the `Shifting` tab (gear ratios/combinations), Rally power phase angles, running-dynamics colour ratings, device battery-low warnings, and strength set rest/volume (`docs/d2/v1-rules-carried.md` C.18).

---

## 2. Page structure (v1 `activity_page.html` two-column layout)

5. **(Y)** **Header (above the columns, full `.wide` width):**
   - Back link (`← Activities`, or `← Calendar` when opened from Calendar).
   - Type & meta line (`.act-type`): e.g. `ROAD RIDE · THU 10 DEC 2026 · EDGE 1050` (using v2 sport/indoor naming and primary recording device from `analysis_bundles.devices`, no raw FIT `TRAINING`).
   - Title row (`.act-title`): glowing sport icon circle (`.act-icon`), activity name `<h1>`, intent chip (`<a class="chip" href="#log">` that opens folded `#log-edit` via `data-opens-log`, 2.0.5 fix #17), and — once Milestone 2 lands — a subtle matched-workout badge when linked to a planned session.
   - **Headline figures (`.act-figures` — 5 across on laptop, 2 across on phone):**
     - **Cycling:** `Distance` (km), `Time`, `Avg Speed` (km/h), `Total Ascent` (m, outdoor only), `Normalised Power` (W — using v2's own `analysis_bundles.cycling.np_w` with the pauses rule, never Garmin's session NP, switchable to `W/kg` via the Power unit switch).
     - **Running / Walking / Hiking:** `Distance`, `Time`, `Avg Pace` (`/km`, switchable to Speed), `Total Ascent` (outdoor only). *(No Calories.)*
     - **Strength:** `Time`, `Work Time`, `Avg HR` (bpm).
     - **Other / Multisport:** `Time`, `Distance` (when present), `Avg HR`.
   - Quiet `Open in Garmin Connect` link directly below.
6. **(Y)** **Two-column body (`.page-cols`):**
   - **Laptop:** `.page-main` (left, wider) holds **Coach notes**, **Route map** (outdoor GPS), **Interactive chart**, and **Detail tabs**; `.page-side` (right) holds **Your log** (v2 intent, RPE/feel, notes, HR check, Get coaching) and **Devices**.
   - **Phone:** single column. When the ride still needs intent/coaching (`.log-first`), **Your log** leads, followed by **Coach notes**, **Map**, **Chart**, **Tabs**, and **Devices**. Once coached, **Coach notes** leads.
7. **(Y) Keeping Map & Chart easy to reach once coached (approved by JP, 12 Dec):**
   - Keep **Coach notes** at the top of `.page-main`, showing the **headline summary, action cards (if pending), and a compact `<details class="coach-more">` toggle** (`Read full note & conversation`) closed by default once read — and **automatically open** whenever the coach has unanswered questions or an un-decided Accept/Decline action card. That way coaching always leads, and the Map & Chart stay immediately visible above the fold.

---

## 3. Route map & Interactive chart (`.page-main`)

8. **(Y)** **Route map (`.map-panel`, outdoor GPS activities only):**
   - Drawn from 1-second `position_lat` / `position_long` stored in `activities_streams` (FIT semicircles × `180 / 2^31`, downsampled cleanly for fast rendering).
   - Start marker (green), finish marker (red-orange), gold stop dots (stops ≥ 2 min from `analysis_bundles` / `science.find_stops`), and a live **white cursor dot** synced to the chart cursor.
   - Route line coloured cleanly in Tron cyan by default — or by Power / HR zone when the chart's unit switch is set to `Zones` (with v1's `.map-legend` zone bar below).
   - **Map tiles (`unknown` — see §6):** v1 used Leaflet + MapTiler (which required an API key). Proposal: use dark OpenStreetMap/CartoDB tiles by default (zero key setup) with a clean offline dark vector fallback when unreachable.
9. **(Y)** **Interactive chart (`.ride-view`, any activity with 1-second streams):**
   - **Line toggle chips (`.chips`):**
     - **Cycling:** `Elevation` (filled behind, outdoor only, on by default), `Power` (on), `Heart Rate` (on), `Cadence` (off by default), `Speed` (off by default), plus `By distance` axis toggle (off = by timer time).
     - **Running / Walking / Hiking:** `Elevation`, `Heart Rate`, `Pace` (faster-higher).
   - **Interactive cursor & keyboard scrubbing:** moving mouse/finger or pressing Left/Right arrow keys shows `.chart-popout` with timestamp/distance, every visible series value, and any stop note; moves the white dot on the Route map in sync. Dashed lines mark series averages.
   - **Chart settings (`<details class="chart-settings">`):** Power units (`W | W/kg | Zones`), Heart rate units (`bpm | % max | Zones`), Pace/Speed (foot sports), and Smoothing (`3 s | 10 s | 30 s | 1 min | 5 min` — default `30 s`, matching v1 `style.css:39-41`). Switching `W / W/kg` or `bpm / % max` updates the headline figures, Stats, and Laps tables together (`activity.js` `.sw` pattern).
   - **Accessible text summary (`<details class="chart-words">`):** v1's `Chart figures` table (`Line`, `Average`, `Lowest`, `Highest`, `At`) plus plain-English stops note.

---

## 4. Detail tabs (`.tabs` — horizontal bar on laptop, 3-column grid on phone)

Tabs shown dynamically per sport and available data (no empty tabs):

10. **(Y) `Stats` tab:** v1's two-column `.stat-cols` grid of `.stat-block` groups (with inline unit switches on Power/HR/Pace blocks and a `More stats` disclosure for secondary blocks), stripped of all Garmin estimates:
    - **Workout Execution** (when a structured workout was followed): `Execution Score` (`86% · Strong`) or ERG `Completed` (`100%`) from `analysis_bundles.execution`.
    - **Power** (cycling with power): `Avg Power`, `Max Power`, `Best 20 min` (`best_power[1200]`), `Normalised Power (NP)`, `Intensity Factor (IF)`, `TSS`, `Work` (kJ), `L/R Balance` (when recorded).
    - **Heart Rate:** `Avg HR`, `Max HR`, `5 s Peak HR` (`hr.max_hr_5s_bpm`).
    - **CycloTron (coaching figures, already in `analysis_bundles`):** `FTP used`, `Max HR used`, `TRIMP`, `Variability Index (VI)`, `Efficiency Factor (EF)`, `Heart Rate Drift`, `Time / Work above FTP` (and `above CP` when CP is set), `W′ lowest point` (kJ & % remaining — v2 upgrade from Skiba 2012!).
    - **Timing & Distance:** `Time`, `Elapsed Time`, `Distance`, `Avg Speed`, `Max Speed` (`Moving Time` & `Avg Moving Pace` on foot sports).
    - **Elevation** (outdoor only): `Total Ascent`, `Total Descent`, `Min Elev`, `Max Elev`.
    - **More stats (collapsed by default):** `Bike Cadence` (Avg/Max), `Pedalling / Position` (Standing time & %, L/R PCO — no C.18 power-phase angles), `Respiration Rate` (Avg/Min/Max brpm), `Temperature` (Avg/Min/Max °C), `Fuel & Fluid` (athlete-logged Food kJ and Fluid ml only, when entered), `Self Evaluation` (RPE & Feel).
11. **(Y) `Zones` tab:**
    - **Heart Rate zones (Z1–Z5)** and **Power zones (Z1–Z7, cycling)** in v1's exact `.zone-list` light-cycle glow bars, showing zone range (bpm or W), band name, bar, time, and %, with footer noting the FTP / Max HR in force on that day (`analysis_bundles.used`).
    - **(P)** Optional collapsed `<details>` for **Garmin's time in zones** (`analysis_bundles.garmin_zones`, already stored) so athletes can check whether their Garmin watch/Edge zones match CycloTron's.
12. **(Y) `Power curve` tab (cycling with power):**
    - Unified **21 durations** (5 s to 6 h, including v2's 3, 7, and 12 min — D2 Part B 3), interactive log-scale curve with `Compare with` dropdown (`This ride only`, `6 weeks`, `90 days`, `All time` from `dataprofile.as_of(day)`), highlighting any duration that set a new 90-day or all-time record.
    - Collapsible `Best power as a table` (`Duration`, `Best W`, `W/kg`, comparison column, and `kJ/kg before` from `analysis_bundles.cycling.best_power`).
13. **(Y) `Efforts` tab (cycling — upgraded with v2 analysis):**
    - Plain-English ride breakdown summary line (`analysis_bundles.cycling.base`).
    - **Sortable Efforts table** (`data-sortable`, v1 `sortable.js`): `Start`, `Effort` (hard / tempo / sweet spot / sprint + v2 `CP efforts` and `Matches` via a clean filter or combined column), `Time`, `Power (W)`, `% FTP`, `HR (bpm)`, `kJ/kg before`.
    - **Steady Z2 blocks** (v2 upgrade from `analysis_bundles.cycling.z2_blocks` / `steady_blocks` — D2 Part B 6): start time, duration, avg power, avg HR, `EF`, `Decoupling %`, `Temp °C` — directly showing the aerobic blocks the coach evaluates!
    - **Climbs** (v2 upgrade from `analysis_bundles.cycling.climbs` — ClimbPro + own detector): start, duration, elevation gain, avg grade %, avg power, % FTP, avg HR.
    - **Durability table** (on long rides with ≥ 10 kJ/kg of work): `After (kJ/kg)` (`10, 15, 20, 25, 30`), `5 min (W)`, `20 min (W)`.
14. **(Y) `Laps` / `Intervals` tab:**
    - Automatically titled `Intervals` when `has_workout` is true (`activities_parts.workout_steps_json` + step scores from `analysis_bundles.execution`), otherwise `Laps` (`activities_parts.laps_json`).
    - Sticky first column (`table-scroll wide`), units under column headers (`.th-unit`), bold `Total` row (`tr.total`). **No Calories column.**
15. **(Y) `Sets` tab (strength training only):**
    - Built from `activities_parts.sets_json` (already stored): plain table of `Set`, `Exercise`, `Time`, `Reps`, `Weight` (omitting C.18 `Volume` and `Rest` per set unless JP asks for them), plus per-exercise summary table.

---

## 5. Right column (`.page-side`): Your log & Devices

16. **(Y) `Your log`:** Keeps v2's exact existing coaching log (`activity.html:41-62` with 2.0.5 fixes #15–#17):
    - Open HR-vs-power check prompt (`.tag-check`) when flagged.
    - `"What did you set out to do?"` segmented intent control (`Unstructured | Easy | Steady | Hard | Test` + 6 test choices, with data-detected hint outline).
    - RPE and Feel selects only when not recorded on the Edge; optional coach notes textarea.
    - `Save and get coaching` primary button + `Save without coaching` secondary button; folds cleanly behind `<details class="log-edit">` (`Edit`) once coached.
17. **(Y) `Devices`:** Plain list from `analysis_bundles.devices` (e.g. `Edge 1050 (recording device)`, `HRM-Pro Plus (heart rate)`, `Rally 200 (bike power)`). No C.18 battery-low badges.
18. **(Y) `Hide / Unhide this activity`:** Kept as a quiet `secondary` button at the foot of the page (`.act-hide`, 2.0.5 fix #16).

---

## 6. Decisions from JP's visual review (12 Dec) & open items for Claude (Tuesday 15 Dec)

1. **(Y) Coach card default state once coached (JP agreed, 12 Dec):** Collapse a read coach note to its headline summary + `Read full note & conversation` toggle so Map & Chart stay above the fold on laptop (auto-open whenever questions or Accept/Decline action cards are waiting).
2. **(Y) Display-only v1 items kept out (JP confirmed, 12 Dec):** Keep all 5 out — `Shifting` tab, Rally power phase angles, running-dynamics colour ratings, device battery warnings, and strength set volume/rest.
3. **Unknown — Map tile provider (for Claude to decide):** v1 used Leaflet + MapTiler (needing an API key in Settings, which v2 does not currently store). JP asked Claude to decide on Tuesday between zero-key dark OSM/CartoDB tiles (with offline dark route fallback) or restoring an optional MapTiler key in Settings.
4. **Unknown — Charting library choice:** v1 used bundled `chart.umd.js` (Chart.js, self-hosted in `CycloTron/app/static/`) for the multi-series 1-second ride chart + power curve, while v2's figure history uses lightweight inline SVG (`cyclotron/web/_chart.py` + `chart.js`). Claude to confirm whether porting v1's self-hosted `chart.umd.js` + `leaflet.js` + `activity.js` + `sortable.js` is preferred for the 1-second ride chart and map.
5. **Unknown — Milestone placement:** Because all required data is already stored in `activities_*` and `analysis_bundles`, this is a clean `web`-only milestone with zero DB migrations. Claude and JP to place it in the roadmap (e.g. right after Milestone 2 or Milestone 3).
