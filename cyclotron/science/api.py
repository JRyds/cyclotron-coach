"""science: every D2 formula and v1 calculation rule as pure functions, and shared fixed lists.

No database and no files: plain data in, plain data out. Names keep v1's where v1 had the rule.
"""

from cyclotron.science._aerobic import STEADY_VI as STEADY_VI
from cyclotron.science._aerobic import ef as ef
from cyclotron.science._aerobic import whole_ride as whole_ride
from cyclotron.science._aerobic import z2_blocks as z2_blocks
from cyclotron.science._climbs import find as find_climbs
from cyclotron.science._cp import fit as fit_cp
from cyclotron.science._cp import low_point as w_prime_low_point
from cyclotron.science._cp import used_in as w_prime_used_in
from cyclotron.science._cp import w_prime_balance as w_prime_balance
from cyclotron.science._efforts_cp import cp_efforts as cp_efforts
from cyclotron.science._efforts_cp import matches as matches
from cyclotron.science._execution import Lap as Lap
from cyclotron.science._execution import Step as Step
from cyclotron.science._execution import completed_pct as completed_pct
from cyclotron.science._execution import score_band as score_band
from cyclotron.science._execution import scored as scored
from cyclotron.science._intensity import BANDS as BANDS
from cyclotron.science._intensity import MIXES as MIXES
from cyclotron.science._intensity import RANGES as RANGES
from cyclotron.science._intensity import SHIFT_POINTS as SHIFT_POINTS
from cyclotron.science._intensity import Band as Band
from cyclotron.science._intensity import bands as bands
from cyclotron.science._intensity import headline as headline
from cyclotron.science._intensity import shares as shares
from cyclotron.science._intensity import shift as shift
from cyclotron.science._load import fitness_fatigue_form as fitness_fatigue_form
from cyclotron.science._load import resting_hr_7d as resting_hr_7d
from cyclotron.science._load import session_rpe as session_rpe
from cyclotron.science._load import trimp as trimp
from cyclotron.science._metrics import BEST_EFFORT_SECONDS as BEST_EFFORT_SECONDS
from cyclotron.science._metrics import best_efforts_at as best_efforts_at
from cyclotron.science._metrics import best_mean as best_mean
from cyclotron.science._metrics import durability as durability
from cyclotron.science._metrics import hr_drift as hr_drift
from cyclotron.science._metrics import hr_minutes as hr_minutes
from cyclotron.science._metrics import intensity as intensity
from cyclotron.science._metrics import last_hour as last_hour
from cyclotron.science._metrics import max_hr_5s as max_hr_5s
from cyclotron.science._metrics import normalized_power as normalized_power
from cyclotron.science._metrics import percentile as percentile
from cyclotron.science._protocols import from_8min as from_8min
from cyclotron.science._protocols import from_20min as from_20min
from cyclotron.science._protocols import from_progression as from_progression
from cyclotron.science._protocols import from_ramp as from_ramp
from cyclotron.science._protocols import ftp_rating as ftp_rating
from cyclotron.science._ride_parts import base as base
from cyclotron.science._ride_parts import breakdown as breakdown
from cyclotron.science._ride_parts import duration_words as duration_words
from cyclotron.science._ride_parts import efforts as efforts
from cyclotron.science._ride_parts import energy_split as energy_split
from cyclotron.science._ride_parts import lap_effort as lap_effort
from cyclotron.science._ride_parts import suggested_tag as suggested_tag
from cyclotron.science._rounding import STEP_TYPES as STEP_TYPES
from cyclotron.science._rounding import clock as clock
from cyclotron.science._rounding import dec as dec
from cyclotron.science._rounding import hm as hm
from cyclotron.science._rounding import km as km
from cyclotron.science._rounding import num as num
from cyclotron.science._rounding import rounded as rounded
from cyclotron.science._rounding import step_type_name as step_type_name
from cyclotron.science._rounding import whole as whole
from cyclotron.science._sections import Inputs as SectionInputs
from cyclotron.science._sections import build as build_sections
from cyclotron.science._steady_blocks import find as steady_blocks
from cyclotron.science._timeline import FIELDS as FIELDS
from cyclotron.science._timeline import Timeline as Timeline
from cyclotron.science._timeline import build as build_timeline
from cyclotron.science._timeline import find_stops as find_stops
from cyclotron.science._timeline import mean as mean
from cyclotron.science._timeline import parse_utc as parse_utc
from cyclotron.science._timeline import timer_offset as timer_offset
from cyclotron.science._timeline import timer_spans as timer_spans
from cyclotron.science._timeline import utc_text as utc_text
from cyclotron.science._timeline import window_means as window_means
from cyclotron.science._vo2max import estimate as vo2max_estimate
from cyclotron.science._vo2max import series as vo2max_series
from cyclotron.science._zones import HR_NAMES as HR_NAMES
from cyclotron.science._zones import POWER_NAMES as POWER_NAMES
from cyclotron.science._zones import half_up as half_up
from cyclotron.science._zones import hr_floors as hr_floors
from cyclotron.science._zones import hr_range as hr_range
from cyclotron.science._zones import hr_zone as hr_zone
from cyclotron.science._zones import hr_zone_seconds as hr_zone_seconds
from cyclotron.science._zones import power_range as power_range
from cyclotron.science._zones import power_starts as power_starts
from cyclotron.science._zones import power_zone as power_zone
from cyclotron.science._zones import power_zone_seconds as power_zone_seconds

__all__ = [
    "BANDS",
    "BEST_EFFORT_SECONDS",
    "Band",
    "FIELDS",
    "HR_NAMES",
    "Lap",
    "MIXES",
    "POWER_NAMES",
    "RANGES",
    "SHIFT_POINTS",
    "STEADY_VI",
    "STEP_TYPES",
    "SectionInputs",
    "Step",
    "Timeline",
    "bands",
    "base",
    "best_efforts_at",
    "best_mean",
    "breakdown",
    "build_sections",
    "build_timeline",
    "clock",
    "completed_pct",
    "cp_efforts",
    "dec",
    "durability",
    "duration_words",
    "ef",
    "efforts",
    "energy_split",
    "find_climbs",
    "find_stops",
    "fit_cp",
    "fitness_fatigue_form",
    "from_20min",
    "from_8min",
    "from_progression",
    "from_ramp",
    "ftp_rating",
    "half_up",
    "headline",
    "hm",
    "hr_drift",
    "hr_floors",
    "hr_minutes",
    "hr_range",
    "hr_zone",
    "hr_zone_seconds",
    "intensity",
    "km",
    "lap_effort",
    "last_hour",
    "matches",
    "max_hr_5s",
    "mean",
    "normalized_power",
    "num",
    "parse_utc",
    "percentile",
    "power_range",
    "power_starts",
    "power_zone",
    "power_zone_seconds",
    "resting_hr_7d",
    "rounded",
    "score_band",
    "scored",
    "session_rpe",
    "shares",
    "shift",
    "steady_blocks",
    "step_type_name",
    "suggested_tag",
    "timer_offset",
    "timer_spans",
    "trimp",
    "utc_text",
    "vo2max_estimate",
    "vo2max_series",
    "w_prime_balance",
    "w_prime_low_point",
    "w_prime_used_in",
    "whole",
    "whole_ride",
    "window_means",
    "z2_blocks",
]
