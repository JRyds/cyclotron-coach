"""The shapes the coach replies in, sent as structured outputs (D3 section 7.3) and checked again in _checks.

Choices (group, table, action kind) are plain strings checked in _checks without regard to case, because the API
may change the case of an enum value (v1 EXT-ANT-004); a Literal would refuse the whole reply.
Free-form objects (an action's content) are sent as a JSON string, as v1 did: structured outputs can't describe one.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, Json

GROUPS = ("load", "aerobic", "pacing", "efforts", "technique", "pattern")
TABLES = ("efforts", "laps", "workout_steps")
ACTION_KINDS = ("coach_profile", "test", "intensity_mix", "break", "plan", "roadmap")
MAX_QUESTIONS = 8  # a ceiling for a broken reply, never a target (v1 coach_notes.MAX_QUESTIONS)
MAX_QUESTION_CHOICES = 5


class Action(BaseModel):
    """A change the coach proposes; an Accept and Decline card under the message (D4)."""

    model_config = ConfigDict(extra="forbid")
    kind: str = Field(description="coach_profile, test, intensity_mix, break, plan or roadmap")
    summary: str = Field(min_length=1, max_length=200, description="What accepting does, in one line")
    content: Json[dict] = Field(description="The proposal as one JSON object written as a string (house rules)")
    reason: str = Field(min_length=1, max_length=400, description="Why, in a sentence")


class Section(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=80, description="What happened, in a few words")
    group: str = Field(description="load, aerobic, pacing, efforts, technique or pattern")
    table: str | None = Field(None, description="Only one listed in rules.tables")
    body: str = Field(min_length=1)
    figures: list[str] = Field(min_length=1, description="Dotted paths of the figures this section rests on")


class Note(BaseModel):
    """A coach note (v1 CoachNote, with the profile proposal widened to an action card)."""

    model_config = ConfigDict(extra="forbid")
    headline: str = Field(min_length=1, max_length=120, description="The finding, not a description")
    opening: str = Field(min_length=1, description="The finding and what it means, two or three sentences")
    summary: str | None = Field(None, description="Full notes only: what the session was and its point")
    sections: list[Section] = Field(default_factory=list, description="Full notes only")
    conditions: str | None = Field(None, max_length=240, description="Full notes only: how the athlete came in")
    looking_ahead: str | None = Field(None, description="Questions or suggestions level only")
    action: Action | None = None


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=400, description="One question about this activity")
    changes: str = Field(min_length=1, max_length=300, description="What the answer would change in the note")


class Check(BaseModel):
    """The check's reply: questions before the note, or the note when no answer would change it."""

    model_config = ConfigDict(extra="forbid")
    questions: list[Question] | None = Field(None, description="Only questions whose answers would change the note")
    note: Note | None = Field(None, description="The note, when no answer would change it")


class Reply(BaseModel):
    """A reply in a conversation: on an activity, in Coach chat or in the first-login chat."""

    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4000)
    figures: list[str] = Field(default_factory=list, description="Dotted paths of the figures the text rests on")
    note: Note | None = Field(None, description="reply stage only: the whole rewritten note, when it changes")
    action: Action | None = None
    choices: list[str] = Field(default_factory=list, description="First-login chat: buttons for a fixed answer")
    questions: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(
        default_factory=list,
        max_length=MAX_QUESTIONS,
        description=(
            "Only in a chat with a `plan` part: every question whose answer would change the plan, "
            "one short question each. No `action` in the same reply."
        ),
    )
    question_choices: list[list[Annotated[str, Field(min_length=1, max_length=80)]]] = Field(
        default_factory=list,
        max_length=MAX_QUESTIONS,
        description=(
            "Optional quick-reply button labels aligned by index with `questions` "
            "(2-4 short options per question, or [] for open-ended questions)."
        ),
    )
