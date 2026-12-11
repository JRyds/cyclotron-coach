"""science: every D2 formula and v1 calculation rule as pure functions, and shared fixed lists.

No database and no files: plain data in, plain data out. Names keep v1's where v1 had the rule.
"""

# ruff: noqa: F401 - re-exports: every name imported here is part of the interface.

from cyclotron.science._aerobic import STEADY_VI, ef, whole_ride, z2_blocks
from cyclotron.science._climbs import find as find_climbs
from cyclotron.science._cp import (
    fit as fit_cp,
    low_point as w_prime_low_point,
    used_in as w_prime_used_in,
    w_prime_balance,
)
from cyclotron.science._efforts_cp import cp_efforts, matches
from cyclotron.science._execution import Lap, Step, completed_pct, score_band, scored
from cyclotron.science._intensity import (
    BANDS,
    MIXES,
    RANGES,
    SHIFT_POINTS,
    Band,
    bands,
    headline,
    shares,
    shift,
)
from cyclotron.science._load import fitness_fatigue_form, resting_hr_7d, session_rpe, trimp
from cyclotron.science._metrics import (
    BEST_EFFORT_SECONDS,
    best_efforts_at,
    best_mean,
    durability,
    hr_drift,
    hr_minutes,
    intensity,
    last_hour,
    max_hr_5s,
    normalized_power,
    percentile,
)
from cyclotron.science._protocols import from_8min, from_20min, from_progression, from_ramp, ftp_rating
from cyclotron.science._ride_parts import (
    base,
    breakdown,
    duration_words,
    efforts,
    energy_split,
    lap_effort,
    suggested_tag,
)
from cyclotron.science._rounding import (
    STEP_TYPES,
    clock,
    dec,
    hm,
    km,
    num,
    rounded,
    step_type_name,
    whole,
)
from cyclotron.science._sections import Inputs as SectionInputs, build as build_sections
from cyclotron.science._steady_blocks import find as steady_blocks
from cyclotron.science._timeline import (
    FIELDS,
    STILL_KPH,
    Timeline,
    build as build_timeline,
    find_stops,
    mean,
    parse_utc,
    timer_offset,
    timer_spans,
    utc_text,
    window_means,
)
from cyclotron.science._vo2max import estimate as vo2max_estimate, series as vo2max_series
from cyclotron.science._zones import (
    HR_NAMES,
    HR_PERCENTS,
    HR_ZONES,
    POWER_NAMES,
    POWER_PERCENTS,
    POWER_ZONES,
    half_up,
    hr_floors,
    hr_range,
    hr_zone,
    hr_zone_seconds,
    power_range,
    power_starts,
    power_zone,
    power_zone_seconds,
)
