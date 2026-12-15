"""Plain-English guides for every figure history pop-out: what it is, what to look for, and how it is worked out."""

# key: (summary under heading, what to look for below chart, how it is worked out below chart)
GUIDES: dict[str, tuple[str, str, str]] = {
    "ftp": (
        "Your benchmark power for a steady hard effort of around an hour — it sets your power training zones and paces your workouts.",
        "Higher means a stronger engine. It moves in steps when you test or accept a coach suggestion rather than jumping ride to ride.",
        "Set by you at setup or in Settings, by a test ride, or by a suggestion you accepted. Garmin's estimate is never used.",
    ),
    "estimated_ftp": (
        "A running estimate of your FTP from your hardest recent rides, shown beside your set FTP as a sense check.",
        "If this climbs above your set FTP and stays there, it may be time to retest or raise your FTP.",
        "95% of your best 20-minute power in the 42 days up to each day. It never overwrites your set FTP automatically.",
    ),
    "cp": (
        "The highest power you can hold steadily without your legs burning out quickly, paired with W′ (your reserve tank for hard surges above it).",
        "Higher Critical Power means faster sustained riding; higher W′ means bigger reserves for short climbs and sprints.",
        "Set from your tests or an accepted result, or estimated from your best efforts across different durations. Each saved change shows as a step.",
    ),
    "max_hr": (
        "The highest heart rate your heart can reach — it anchors your five heart-rate training zones.",
        "Changes very rarely and usually edges down slowly with age, so expect a flat line unless you retest.",
        "Set by you at setup or in Settings. Your heart-rate zones follow it automatically.",
    ),
    "weight": (
        "Your body weight over time — used with power to calculate climbing strength, VO2 max, and late-ride durability.",
        "Day-to-day shifts of 0.5–1 kg are normal water changes; follow the dashed 7-day average for the real direction.",
        "Your weigh-ins synced from Garmin, shown with a dashed 7-day average. Never typed in here.",
    ),
    "fitness": (
        "Tracks the training you've banked, how tired you are right now, and how fresh your legs are.",
        "Fitness (blue) rises slowly with steady training; Fatigue (amber) reacts fast; Form (green) near zero or positive means fresher legs.",
        "Fitness is your 42-day average daily load, Fatigue is your 7-day average, and Form is yesterday's Fitness minus yesterday's Fatigue.",
    ),
    "fatigue": (
        "How much training stress your body is carrying from the past week.",
        "Rises quickly after hard blocks and drops during easy days — high fatigue is normal while building, as long as recovery follows.",
        "Your daily training load averaged over about 7 days.",
    ),
    "form": (
        "How fresh or tired your legs are right now, balancing your banked fitness against recent fatigue.",
        "Slightly negative is normal during a build block; rising toward zero or positive means your legs are freshening up.",
        "Yesterday's Fitness (42-day average load) minus yesterday's Fatigue (7-day average load).",
    ),
    "load_7d": (
        "Total training stress from the last 7 days compared against your usual weekly load.",
        "Staying near or slightly above the dashed usual line builds fitness steadily; sharp spikes above it mean extra fatigue to recover from.",
        "The sum of your last 7 days of training load against your usual week (the average of the 6 weeks before).",
    ),
    "fitness_line": (
        "Shows whether your heart is doing less work for the same easy-ride power — the clearest sign your aerobic engine is growing.",
        "Rising percentages mean more watts for the same heart rate on steady rides. Green marks a clear rise; amber flags a dip.",
        "Compares your recent Efficiency Factor (last 6 steady rides) and watts at your set HR (last 28 days) against your baseline from steady endurance rides.",
    ),
    "ef": (
        "How many watts you produce for each heartbeat on steady endurance rides — a direct measure of aerobic efficiency.",
        "Higher is better. As your aerobic fitness builds, you hold more power at the same heart rate (or the same power at a lower heart rate).",
        "Normalised Power divided by average heart rate, taking the median of your steady endurance rides over 6 weeks.",
    ),
    "durability": (
        "How much power you can still hold when your legs are already tired late in a long ride — shows how well your endurance holds up.",
        "Higher is better. A rising line means you fade less in the second half of long rides.",
        "Your best 20-minute power after 10 kJ/kg of work (roughly 1.5–2 hours of steady riding, adjusted for body weight) on long rides with power.",
    ),
    "vo2max": (
        "An estimate of your body's top oxygen-using capacity on the bike — the ceiling of your aerobic engine.",
        "Higher is stronger. It moves gradually with consistent training and body-weight changes.",
        "Estimated from your best 5-minute power per kg in the last 6 weeks (Sitko et al. 2021). Garmin's estimate is never used.",
    ),
    "resting_hr": (
        "Your lowest overnight heart rate — a simple daily check on recovery, illness, and stress.",
        "Lower and steady is a good sign; a jump of several beats above your dashed 7-day average often signals fatigue, poor sleep, or a coming bug.",
        "Garmin's daily resting heart rate, shown with a dashed 7-day average. Missing days stay blank.",
    ),
    "hrv": (
        "The tiny beat-to-beat variation in your overnight heart rate — reflects how well your nervous system is recovering.",
        "Higher or steady in your usual range means you're absorbing training well; a multi-day drop below your 7-day average can signal stress or fatigue.",
        "Garmin's overnight HRV average for each night, shown with a dashed 7-day average.",
    ),
    "sleep": (
        "Total time asleep each night — the main engine of training recovery and adaptation.",
        "Watch the dashed 7-day average alongside single nights; several short nights in a row blunt recovery even when training load looks modest.",
        "Garmin's recorded sleep time for each night, shown with a dashed 7-day average.",
    ),
    "breathing": (
        "How many breaths per minute you take while asleep — usually rock-steady, which makes sudden shifts easy to spot.",
        "A flat line near your usual range is normal; a sudden upward jump over a night or two can be an early sign of illness or heavy strain.",
        "Garmin's overnight average breathing rate for each night, shown with a dashed 7-day average.",
    ),
}


def guide_for(key: str, fallback_how: str) -> dict[str, str]:
    summary, look_for, how = GUIDES.get(key, ("", "", fallback_how))
    return {"summary": summary, "look_for": look_for, "how": how}
