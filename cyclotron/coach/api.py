"""coach: coach threads, messages, note versions, the package each call was sent, reply checks, calls and token
use, and the coaching-methods text. The only module that imports anthropic (D3 section 1.1).

Get coaching on an activity: start() asks the coach's questions or writes the note; answer() sends the answers
(blank ones skipped) and writes the note; reply() continues the thread. chat() and onboarding() use the same
machinery without an activity. Nothing spends tokens without the athlete pressing a button (D4).
"""

from cyclotron.coach._chat import chat, decide, new_plan_thread, onboarding
from cyclotron.coach._client import (
    DEFAULT_MODEL,
    EFFORTS,
    CoachPaused,
    paused_reason,
    test_key,
)
from cyclotron.coach._flow import CoachError, answer, reply, start, why_not, write_again
from cyclotron.coach._restart import start_again, supersede_old_cards
from cyclotron.coach._roadmap import active as active_roadmap, for_plan as roadmap_summary
from cyclotron.coach._store import noted_activities
from cyclotron.coach._view import chats, needs_you, open_plan, seen, thread, thread_id, what_the_coach_saw

__all__ = [
    "DEFAULT_MODEL",
    "EFFORTS",
    "CoachError",
    "CoachPaused",
    "active_roadmap",
    "answer",
    "chat",
    "chats",
    "decide",
    "needs_you",
    "new_plan_thread",
    "noted_activities",
    "onboarding",
    "open_plan",
    "paused_reason",
    "reply",
    "roadmap_summary",
    "seen",
    "start",
    "start_again",
    "supersede_old_cards",
    "test_key",
    "thread",
    "thread_id",
    "what_the_coach_saw",
    "why_not",
    "write_again",
]
