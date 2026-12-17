"""Structured v2 coach profile models, validation, and compact coach rendering (Onboarding Slice 1a).

Matches docs/drafts/onboarding.md and docs/d2/coaching-architecture.md:
- Step 2 (week): days + minutes per day, trainer, ERG.
- Step 3 (other_sessions): up to 6 structured non-cycling sessions with leg-fatigue flag.
- Step 4 (away): up to 5 future away date ranges (<= 60 days each).
- Step 5 (goals): up to 3 dated goals (4 power figures or 4 event types) with one Main, or Maintenance.
- Step 6 (injuries): current injuries only (Yes/No, up to 5 rows, 100-char note).
- Step 7 (preferences): intensity_mix + single 500-char notes box.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cyclotron.athletes._profile_models import Day, ProfileError

SCHEMA_VERSION_V2 = 2
DAY_SHORT = {d: d[:3] for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}
DAY_MINUTES = (30, 45, 60, 90, 120, 180, 240)
TRAINERS = ("smart_trainer", "rollers", "basic_trainer", "no_indoor", "other")
OTHER_ACTIVITIES = ("strength", "walking", "hiking", "running", "swimming", "yoga", "other")
LEG_ACTIVITIES = ("strength", "running", "hiking")
LEG_FATIGUE = ("yes", "a_little", "no")
SESSION_MINUTES = (15, 20, 30, 45, 60, 90, 120)
AWAY_KINDS = ("holiday", "busy", "other")
EVENT_TYPES = ("gran_fondo", "race", "brevet", "multi_day")
POWER_MEASURES = ("ftp", "best_5min", "best_20min", "watts_at_z2")
INJURY_AREAS = ("knee", "hip", "lower_back", "neck_shoulder", "hand_wrist", "foot_ankle", "other")
INTENSITY_MIXES = ("pyramidal", "polarised", "threshold", "not_sure")
FTP_METHODS = ("test_20m", "ramp_test", "other_test", "hard_ride", "guess")
MAX_HR_METHODS = ("max_test", "hard_ride", "guess")
DROPPED_V1_SECTIONS = frozenset(("background", "current_training", "kit", "biomechanics"))
V2_SECTIONS = ("week", "other_sessions", "away", "goals_v2", "injuries_v2", "preferences")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WeekV2(_Strict):
    days: dict[Day, int]
    trainer: Literal[TRAINERS] | None = None
    trainer_other: str = Field(default="", max_length=40)
    erg: bool | None = None

    @model_validator(mode="after")
    def _check_week(self):
        if not self.days:
            raise ValueError("choose at least one riding day")
        for day, mins in self.days.items():
            if mins not in DAY_MINUTES:
                raise ValueError(f"{day}: minutes must be one of {DAY_MINUTES}")
        if self.trainer == "other" and not self.trainer_other.strip():
            raise ValueError("trainer_other is required when trainer is 'other'")
        if self.trainer != "other":
            self.trainer_other = ""
        if self.trainer != "smart_trainer":
            self.erg = None
        return self


class OtherSessionV2(_Strict):
    activity: Literal[OTHER_ACTIVITIES]
    name: str = Field(default="", max_length=40)
    times: int = Field(ge=1, le=7)
    days: list[Day] = Field(default_factory=list)
    minutes: int
    legs: Literal[LEG_FATIGUE] | None = None

    @model_validator(mode="after")
    def _check_session(self):
        if self.activity == "other" and not self.name.strip():
            raise ValueError("name is required when activity is 'other'")
        if self.activity != "other":
            self.name = ""
        if self.minutes not in SESSION_MINUTES:
            raise ValueError(f"minutes must be one of {SESSION_MINUTES}")
        if len(set(self.days)) != len(self.days):
            raise ValueError("duplicate days are not allowed")
        if len(self.days) > self.times:
            raise ValueError("more usual days ticked than times a week")
        if self.activity in LEG_ACTIVITIES and self.legs is None:
            raise ValueError("legs is required for strength, running and hiking")
        if self.activity not in LEG_ACTIVITIES:
            self.legs = None
        return self


class OtherSessionsV2(_Strict):
    sessions: list[OtherSessionV2] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def _unique_activity(self):
        kinds = [s.activity for s in self.sessions]
        if len(set(kinds)) != len(kinds):
            raise ValueError("each activity kind can appear at most once")
        return self


class AwayRangeV2(_Strict):
    from_date: date
    to_date: date
    kind: Literal[AWAY_KINDS] = "holiday"

    @model_validator(mode="after")
    def _check_span(self):
        if self.to_date < self.from_date:
            raise ValueError("to_date must be on or after from_date")
        if (self.to_date - self.from_date).days > 60:
            raise ValueError("away range cannot exceed 60 days")
        return self


class AwayV2(_Strict):
    ranges: list[AwayRangeV2] = Field(default_factory=list, max_length=5)


class GoalV2(_Strict):
    kind: Literal["metric", "event"]
    measure: Literal[POWER_MEASURES] | None = None
    target_value: int | float | None = None
    event_name: str = Field(default="", max_length=60)
    event_type: Literal[EVENT_TYPES] | None = None
    days: int | None = None
    distance_km: int | None = None
    climbing_m: int | None = None
    by: date
    main: bool = False

    @model_validator(mode="after")
    def _check_goal(self):
        if self.kind == "metric":
            if self.measure is None:
                raise ValueError("metric goal requires measure")
            if self.target_value is None or not (30 <= self.target_value <= 600):
                raise ValueError("target_value must be between 30 and 600 W")
            self.event_name, self.event_type, self.days = "", None, None
            self.distance_km, self.climbing_m = None, None
            return self
        if not self.event_name.strip():
            raise ValueError("event goal requires event_name")
        if self.event_type is None:
            raise ValueError("event goal requires event_type")
        if self.event_type == "multi_day":
            if self.days is None or not (2 <= self.days <= 30):
                raise ValueError("multi_day event requires days between 2 and 30")
        else:
            self.days = None
        if self.distance_km is not None and not (1 <= self.distance_km <= 10000):
            raise ValueError("distance_km must be between 1 and 10,000")
        if self.climbing_m is not None and not (0 <= self.climbing_m <= 20000):
            raise ValueError("climbing_m must be between 0 and 20,000")
        self.measure, self.target_value = None, None
        return self


class GoalsV2(_Strict):
    maintenance: bool = False
    goals: list[GoalV2] = Field(default_factory=list, max_length=3)

    @model_validator(mode="after")
    def _check_goals(self):
        if self.maintenance:
            if self.goals:
                raise ValueError("maintenance cannot be combined with dated goals")
            return self
        if not self.goals:
            raise ValueError("add at least one goal or select maintenance")
        if sum(1 for g in self.goals if g.main) != 1:
            raise ValueError("exactly one goal must be marked main")
        return self


class InjuryV2(_Strict):
    area: Literal[INJURY_AREAS]
    area_other: str = Field(default="", max_length=40)
    note: str = Field(default="", max_length=100)

    @model_validator(mode="after")
    def _check_injury(self):
        if self.area == "other" and not self.area_other.strip():
            raise ValueError("area_other is required when area is 'other'")
        if self.area != "other":
            self.area_other = ""
        return self


class InjuriesV2(_Strict):
    has_injury: bool = False
    injuries: list[InjuryV2] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def _check_list(self):
        if not self.has_injury and self.injuries:
            raise ValueError("injuries must be empty when has_injury is false")
        if self.has_injury and not self.injuries:
            raise ValueError("at least one injury is required when has_injury is true")
        return self


class PreferencesV2(_Strict):
    intensity_mix: Literal[INTENSITY_MIXES] = "not_sure"
    notes: str = Field(default="", max_length=500)


V2_MODELS: dict[str, type[_Strict]] = {"week": WeekV2, "other_sessions": OtherSessionsV2, "away": AwayV2, "goals_v2": GoalsV2, "injuries_v2": InjuriesV2, "preferences": PreferencesV2}  # fmt: skip


def check_v2(section: str, content: dict) -> dict:
    model = V2_MODELS.get(section)
    if model is None:
        raise ProfileError(f"unknown v2 profile section {section!r}")
    try:
        return model.model_validate(content).model_dump(mode="json")
    except ValidationError as err:
        problems = "; ".join(f"{'.'.join(map(str, e['loc'])) or section}: {e['msg']}" for e in err.errors())
        raise ProfileError(problems) from None


def _compact_v2(sections: dict) -> dict:
    out: dict = {}
    if w := sections.get("week"):
        wk: dict = {"days": {DAY_SHORT[d]: m for d, m in (w.get("days") or {}).items() if d in DAY_SHORT}}
        if w.get("trainer"):
            wk["trainer"] = w["trainer_other"] if w["trainer"] == "other" and w.get("trainer_other") else w["trainer"]
        if w.get("erg") is not None:
            wk["erg"] = w["erg"]
        out["week"] = wk
    if os_sec := sections.get("other_sessions"):
        rows = []
        for s in os_sec.get("sessions") or []:
            row = {"a": s["name"] if s["activity"] == "other" else s["activity"], "n": s["times"], "m": s["minutes"]}
            if s.get("days"):
                row["d"] = [DAY_SHORT[d] for d in s["days"] if d in DAY_SHORT]
            if s.get("legs"):
                row["legs"] = s["legs"]
            rows.append(row)
        if rows:
            out["other"] = rows
    if aw := sections.get("away"):
        rows = [{"from": r["from_date"], "to": r["to_date"], "kind": r["kind"]} for r in aw.get("ranges") or []]
        if rows:
            out["away"] = rows
    if gsec := sections.get("goals_v2"):
        if gsec.get("maintenance"):
            out["goals"] = {"maintenance": True}
        elif gsec.get("goals"):
            items = []
            for g in gsec["goals"]:
                if g["kind"] == "metric":
                    it = {"k": "metric", "m": g["measure"], "v": g["target_value"], "by": g["by"]}
                else:
                    it = {"k": "event", "name": g["event_name"], "et": g["event_type"], "by": g["by"]}
                    for src, dst in (("days", "days"), ("distance_km", "km"), ("climbing_m", "m_up")):
                        if g.get(src) is not None:
                            it[dst] = g[src]
                if g.get("main"):
                    it["main"] = True
                items.append(it)
            out["goals"] = items
    if isec := sections.get("injuries_v2"):
        if isec.get("has_injury") and isec.get("injuries"):
            out["injuries"] = [
                {
                    "area": i["area_other"] if i["area"] == "other" else i["area"],
                    **({"note": i["note"]} if i.get("note") else {}),
                }
                for i in isec["injuries"]
            ]
    if pref := sections.get("preferences"):
        if pref.get("intensity_mix") and pref["intensity_mix"] != "not_sure":
            out["mix"] = pref["intensity_mix"]
        if pref.get("notes"):
            out["notes"] = pref["notes"]
    return out


def compact_for_coach(sections: dict | None) -> dict | None:
    """Compact coach-facing profile JSON: omits dropped v1 sections and empty fields."""
    if not sections:
        return None
    if any(k in V2_MODELS for k in sections):
        return _compact_v2(sections)
    out = {k: v for k, v in sections.items() if k not in DROPPED_V1_SECTIONS}
    if "indoor_setup" in out and isinstance(out["indoor_setup"], dict):
        out["indoor_setup"] = {
            k: v for k, v in out["indoor_setup"].items() if k != "power_source" and v not in ("", None)
        }
    return out
