"""activities: activity records, the stored FIT parts and streams, Garmin's non-estimate figures (moving
time, food, drink) and what the athlete sets on an activity. Every function takes athlete_id first."""

from cyclotron.activities._input import (
    CHECK_NOTE_MAX,
    FEEL_CHOICES,
    INTENTS,
    LABEL_LINES,
    LABEL_NAMES,
    LABELS,
    TESTS,
    answer_check as answer_check,
    feel_name,
    get as get_input,
    set_input as set_input,
)
from cyclotron.activities._store import (
    GARMIN_KJ_PER_KCAL,
    add_from_fit,
    fit_file,
    food_kj,
    get,
    hide,
    list_items as list,  # noqa: A004 - the interface name D3 gives
    streams,
)

__all__ = [
    "CHECK_NOTE_MAX",
    "FEEL_CHOICES",
    "GARMIN_KJ_PER_KCAL",
    "INTENTS",
    "LABELS",
    "LABEL_LINES",
    "LABEL_NAMES",
    "TESTS",
    "add_from_fit",
    "answer_check",
    "feel_name",
    "fit_file",
    "food_kj",
    "get",
    "get_input",
    "hide",
    "list",
    "set_input",
    "streams",
]
