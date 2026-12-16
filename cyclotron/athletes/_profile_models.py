"""The fixed shape of each coach profile section (v1 profile_models.py, carried as it was).

In v2 the whole profile is one versioned document (athletes_coach_profiles); each section is checked
against its model here before a version is saved. Changing a model: raise SCHEMA_VERSION and add a
migration that converts the stored documents.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SCHEMA_VERSION = 1

Day = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAYS: tuple[str, ...] = Day.__args__
MEASURES = ("watts_at_z2", "ftp", "best_5min", "best_20min", "weight", "other")


class Section(BaseModel):
    """The base of every structured profile section: strict, no extra fields."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Text(Section):
    """background, notes, biomechanics: the athlete's own words, as notes."""

    text: str = Field(max_length=5000)


class Availability(Section):
    """Days the athlete can train and their long day."""

    days: list[Day]
    long_day: Day | None = None


class IndoorSetup(Section):
    """The athlete's trainer and power source indoors."""

    trainer: str = Field(max_length=300)
    power_source: str = Field(max_length=300)
    erg: bool | None = None


class Bike(Section):
    """One bike and whether it has a power meter."""

    name: str = Field(min_length=1, max_length=80)
    power_meter: bool
    notes: str = Field(default="", max_length=300)
    fit: str = Field(default="", max_length=5000)  # bike fit numbers, pasted as given


class Kit(Section):
    """The athlete's bikes."""

    bikes: list[Bike]


class CurrentTraining(Section):
    """How the athlete trains now."""

    company: Literal["solo", "group", "mixed"] | None = None
    notes: str = Field(default="", max_length=600)


class TrainingPreferences(Section):
    """Training style and the intensity mix the athlete aims for."""

    style: Literal["structured", "unstructured", "mixed"] | None = None
    # The intensity mix the athlete aims for (0.9.22): the coach flags 4-week bands that don't fit it.
    intensity_mix: Literal["pyramidal", "polarised", "threshold"] | None = None
    notes: str = Field(default="", max_length=600)


class OtherActivity(Section):
    """One other sport or activity."""

    name: str = Field(min_length=1, max_length=60)
    notes: str = Field(default="", max_length=300)


class OtherActivities(Section):
    """The athlete's other activities."""

    activities: list[OtherActivity]


class Injury(Section):
    """One injury, current or past."""

    area: str = Field(min_length=1, max_length=80)
    status: Literal["current", "past"]
    notes: str = Field(default="", max_length=300)


class Injuries(Section):
    """The athlete's injuries, or none."""

    injuries: list[Injury]
    none: bool = False
    notes: str = Field(default="", max_length=600)

    @model_validator(mode="after")
    def none_means_none(self):
        """Reject none ticked with injuries listed."""
        if self.none and self.injuries:
            raise ValueError("'none' is ticked but injuries are listed")
        return self


class Goal(Section):
    """One goal: a metric, an event or a general aim."""

    type: Literal["metric", "event", "general"]
    measure: Literal[MEASURES] | None = None
    target: str = Field(default="", max_length=120)
    target_value: int | float | None = Field(default=None, gt=0)
    by: date | None = None
    text: str = Field(default="", max_length=500)

    model_config = ConfigDict(extra="forbid", strict=False)  # 'by' arrives as an ISO date string

    @model_validator(mode="after")
    def metric_needs_measure(self):
        """A metric goal needs a measure; other goals have none."""
        if self.type == "metric" and self.measure is None:
            raise ValueError("a metric goal needs a measure")
        if self.type != "metric" and self.measure is not None:
            raise ValueError("only metric goals have a measure")
        return self


class Goals(Section):
    """The athlete's goals."""

    goals: list[Goal]


class CoachSettings(Section):
    """How much the coach asks and suggests, and how much detail it gives."""

    input_level: Literal["reviews only", "questions", "suggestions"] | None = None
    detail: Literal["brief", "standard", "full"] | None = None
    encouragement: Literal["measured", "moderate", "plenty"] | None = None
    language: Literal["English"] = "English"


# Sections stored as documents in profile_sections, by key.
DOCUMENTS: dict[str, type[Section]] = {
    "background": Text,
    "current_training": CurrentTraining,
    "indoor_setup": IndoorSetup,
    "kit": Kit,
    "injuries": Injuries,
    "training_preferences": TrainingPreferences,
    "other_activities": OtherActivities,
    "biomechanics": Text,
    "coach_settings": CoachSettings,
    "notes": Text,
}
# Sections checked here but stored as rows in their own tables.
TABLES: dict[str, type[Section]] = {"availability": Availability, "goals": Goals}


class ProfileError(ValueError):
    """A section's content doesn't fit its model. The message says what's wrong, field by field."""


def check(section: str, content: dict) -> dict:
    """The content in its checked form, ready to store as JSON. Raises ProfileError if it doesn't fit."""
    model = DOCUMENTS.get(section) or TABLES.get(section)
    if model is None:
        raise ProfileError(f"unknown profile section {section!r}")
    try:
        return model.model_validate(content).model_dump(mode="json")
    except ValidationError as error:
        problems = "; ".join(f"{'.'.join(map(str, e['loc'])) or section}: {e['msg']}" for e in error.errors())
        raise ProfileError(problems) from None
