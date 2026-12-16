"""Plain-English guides for every figure history pop-out: what it is, what to look for, and how it is worked out."""

# key: (summary under heading, what to look for below chart, how it is worked out below chart)
GUIDES: dict[str, tuple[str, str, str]] = {
    "ftp": (
        "Your benchmark power for a steady hard effort of around an hour. It sets your seven power training zones.",
        "Moves in steps only when you update your FTP in Settings, rather than changing ride to ride.",
        "Set by you at setup or in Settings. Garmin's estimate is never used. Each change shows as a step.",
    ),
    "estimated_ftp": (
        "A running estimate of your FTP from your hardest recent rides, shown beside your set FTP as a sense check.",
        "Shown beside your set FTP. If it sits well above your set FTP, consider an FTP test.",
        "95% of your best 20-minute power in the 42 days up to each day. It never overwrites your set FTP automatically.",
    ),
    "cp": (
        "The highest power you can sustain for a long time without running out, paired with W′ (the fixed reserve of work you can do above it).",
        "Higher Critical Power means more sustained power over long efforts. This chart tracks your saved Critical Power values (W′ is shown on Home).",
        "Shows your saved Critical Power values as steps. When none is saved, Home shows a 90-day estimate from your best 3, 7 and 12-minute efforts; that estimate is not plotted here.",
    ),
    "max_hr": (
        "The highest heart rate you can reach. It anchors your five heart-rate training zones.",
        "Usually stays flat as a step line and only changes when you update it in Settings.",
        "Set by you at setup or in Settings. Your heart-rate zones follow it automatically.",
    ),
    "weight": (
        "Your body weight over time, used with power to work out W/kg, Cycling VO2 max, and durability (kJ/kg).",
        "Single weigh-ins vary from day to day; the dashed 7-day average smooths them out (shown with at least 2 weigh-ins in 7 days).",
        "Your Garmin weigh-ins, and any weight you entered at setup, shown with a dashed 7-day average.",
    ),
    "fitness": (
        "Tracks your longer-term training load (Fitness), recent load (Fatigue), and the balance between them (Form), across all activities with heart rate.",
        "Fitness (cyan) moves slowly over weeks; Fatigue (orange) reacts quickly to recent days; Form (green) rises when recent load is lighter than your longer-term average and dips during heavier blocks.",
        "Exponentially weighted averages of daily heart-rate load (TRIMP) from your first activity: Fitness over 42 days, Fatigue over 7 days, and Form is yesterday's Fitness minus yesterday's Fatigue.",
    ),
    "fatigue": (
        "A short-term weighted average of your daily heart-rate training load (TRIMP).",
        "Rises quickly after heavier days and falls quickly on lighter days. Read it against your own history alongside Fitness and Form.",
        "A 7-day exponentially weighted average of your daily heart-rate load (TRIMP), updated each day from your first activity.",
    ),
    "form": (
        "The gap between your longer-term load (Fitness) and recent load (Fatigue) coming into each day.",
        "Dips negative when recent 7-day load sits above your 42-day Fitness, and rises toward or above zero when recent load eases off. Read it against your own history.",
        "Yesterday's Fitness (42-day weighted average TRIMP) minus yesterday's Fatigue (7-day weighted average TRIMP).",
    ),
    "load_7d": (
        "Total heart-rate training load (TRIMP) over the last 7 days, plotted against your usual weekly load.",
        "Compare the solid line against the dashed usual line to see whether the last 7 days were lighter, close to usual, or heavier than your recent norm.",
        "The sum of your last 7 days of training load against your usual week (the average of the 6 weeks before). Usual load appears after 49 days of history.",
    ),
    "fitness_line": (
        "Tracks the percentage change in your steady endurance-ride efficiency (watts relative to heart rate) against your baseline.",
        "Higher percentages mean more watts for the same heart rate than your baseline on steady endurance rides. On Home, it turns green after a >3% rise over 7 days (with the last 2 endurance rides agreeing) and red-orange after a >3% drop.",
        "Compares your recent Efficiency Factor (last 6 steady rides) and watts at your set HR (last 28 days) against your baseline from steady endurance rides. The baseline locks after 6 weeks and at least 5 endurance rides.",
    ),
    "ef": (
        "Normalised Power divided by average heart rate (W/bpm) on rides the data classifies as steady endurance.",
        "Higher means more power for the same heart rate over time. Read it over several rides, as heat and fatigue also raise heart rate.",
        "Normalised Power divided by average heart rate, taking the median of your last 6 steady endurance rides on each day.",
    ),
    "durability": (
        "How much power you can still hold when your legs are already tired late in a long ride.",
        "Higher watts mean more 20-minute power held after 10 kJ/kg of prior work. Read it alongside your fresh power and how hard the earlier part of the ride was.",
        "Your best 20-minute power after 10 kJ/kg of work already done in the ride (needs power and a Garmin weigh-in).",
    ),
    "vo2max": (
        "An estimate of your top oxygen-using capacity on the bike.",
        "Higher means a stronger best 5-minute W/kg effort in the last 6 weeks. It can drop when an older hard effort passes 6 weeks ago without meaning you lost fitness.",
        "Estimated from your best 5-minute power per kg in the last 6 weeks (Sitko et al. 2021). Garmin's estimate is never used.",
    ),
    "resting_hr": (
        "Garmin's daily resting heart rate, tracked alongside your 7-day average.",
        "Single mornings are noisy on their own. Watch the dashed 7-day average over several days against your usual range (shown on Home).",
        "Garmin's daily resting heart rate, shown with a dashed 7-day average (needs at least 3 readings). Missing days stay blank.",
    ),
    "hrv": (
        "Garmin's overnight heart-rate variability average (ms), tracked against your usual range.",
        "Single nights vary. Follow the dashed 7-day average over several days against your usual range (shown on Home).",
        "Garmin's overnight HRV average for each night, shown with a dashed 7-day average.",
    ),
    "sleep": (
        "Total time asleep recorded by Garmin each night (sleep stages and Sleep Score are not used).",
        "Watch the dashed 7-day average against your usual range (shown on Home). Short sleep can raise how hard riding feels and lower endurance.",
        "Garmin's recorded sleep time for each night, shown with a dashed 7-day average.",
    ),
    "breathing": (
        "Garmin's overnight average breathing rate (breaths per minute), tracked alongside your 7-day average.",
        "Watch the dashed 7-day average against your usual range (shown on Home). The coach reads sustained shifts over several nights, not a single night.",
        "Garmin's overnight average breathing rate for each night, shown with a dashed 7-day average.",
    ),
}


def guide_for(key: str, fallback_how: str) -> dict[str, str]:
    summary, look_for, how = GUIDES.get(key, ("", "", fallback_how))
    return {"summary": summary, "look_for": look_for, "how": how}
