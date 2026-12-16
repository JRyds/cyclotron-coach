"""Workout and calendar constants carried from v1 app/workouts.py (annex Part D, E.24)."""

from cyclotron.science import api as science

STEP_TYPES = {  # stored value: Connect's name
    "warmup": "Warm up",
    "active": "Bike",
    "recover": "Recover",
    "rest": "Rest",
    "cooldown": "Cool down",
    "other": "Other",
}
DURATION_KINDS = {
    "time": "Time",
    "distance": "Distance",
    "lap_press": "Lap Button Press",
    "calories": "Calories",
    "hr_below": "Heart Rate Below",
    "hr_above": "Heart Rate Above",
    "power_below": "Power Below",
    "power_above": "Power Above",
}
TARGET_KINDS = {
    "open": "No Target",
    "speed": "Speed",
    "cadence": "Bike Cadence",
    "hr_zone": "Heart Rate Zone",
    "hr_pct_max": "Custom Heart Rate",
    "power_zone": "Power Zone",
    "power_pct_ftp": "Custom Power",
}
FAMILY = {  # a secondary target can't be of the primary's family (Connect's builder)
    "power_zone": "power",
    "power_pct_ftp": "power",
    "hr_zone": "hr",
    "hr_pct_max": "hr",
    "cadence": "cadence",
    "speed": "speed",
}
POWER_ZONES = science.POWER_ZONES
HR_ZONES = science.HR_ZONES
POWER_PCT_RANGE = (30, 300)  # % of FTP (JP 29 Nov: 300, so ramp tests fit)
HR_PCT_RANGE = (50, 100)  # % of max HR (JP 29 Nov)
CADENCE_RANGE = (1, 255)  # rpm, the FIT field's range
NON_ERG_MIN_S = 180  # 3 minutes (JP 29 Nov)
MAX_STEP_S = 86399
MAX_STEP_M = 42_949_672  # the FIT duration field (uint32 centimetres)
MAX_STEP_KCAL = 4_294_967_295  # the FIT duration field (uint32)
REPEAT_COUNT_RANGE = (2, 99)
NAME_MAX = 80
NOTES_MAX = 512
NOTE_MAX = 200
Z7_CEILING_W = 2000  # power Z7 has no top; a target leaving CycloTron needs one (JP 29 Nov)
CHART_OPEN_S = 300  # an untimed step is drawn as 5 minutes wide

STEP_COLUMNS = (
    "step_no",
    "step_type",
    "duration_kind",
    "duration_s",
    "duration_m",
    "duration_kcal",
    "duration_pct",
    "repeat_from_step",
    "repeat_count",
    "skip_last_recover",
    "note",
)
TARGET_COLUMNS = (
    "step_no",
    "slot",
    "kind",
    "zone",
    "low_pct",
    "high_pct",
    "low_rpm",
    "high_rpm",
    "low_kmh",
    "high_kmh",
)
