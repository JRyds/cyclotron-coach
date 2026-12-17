"""Guards on cyclotron/coach/methods.md wording, source leakage, token budget and system() output."""

import re
from pathlib import Path

from cyclotron.coach import _package

METHODS_PATH = Path(__file__).resolve().parents[1] / "methods.md"
HOUSE_PATH = Path(__file__).resolve().parents[1] / "house.md"

# Baseline word counts:
# - methods.md before 16 Dec coach-wording edits: 2968 (coach-wording added 547 -> 3515).
# - M3 slice 2 added Q2-Q4 planning rules + tidy (102 words -> 3617) and +43 words in house.md (587 -> 630).
# - M3 slice 3 added the plan content shape and basis rule to house.md (+118 words -> 748, under its +150 cap).
# - plan-workout-wording added the <workout> format and worked JSON example to house.md (+236 words -> 984, cap +260).
# - plan-fixes updates voice/planning rules in methods.md (+51 words -> 3668) and house.md (+121 words -> 1105).
# - plan-ask-first adds ask-first, paragraph, and non-ERG distance/calorie wording (combined cap +150 words).
PLAN_FIXES_METHODS_WORDS = 3668
PLAN_FIXES_HOUSE_WORDS = 1105
MAX_PLAN_ASK_FIRST_TOTAL_WORDS = 150

UNIQUE_PHRASES = (
    "when the week already holds two",
    "never promise a gain",
    "rehearsal for an event",
    "**Staying tired.**",
    "Decide as a coach and give the reason in one sentence",
    "which days they lift",
    "never give an event power target",
    "Plan at most two sessions a week with Above threshold work.",
    "Build each week from the athlete's training days and their riding in the last 6 weeks",
    "With no dated goal, alternate base and build",
    "Suggest a test only when the signs say so",
    "A missed session with Above threshold work is dropped",
    "a review of heavy lifting",
    "Never write a figure's path, a workout key or a section number in the text",
    "Never mention sources, studies, published rules or",
    "In a chat or plan reply use at most three numbers",
    "Easy rides of 30 minutes or less are one step with one target.",
    "A plan reply says in a few sentences what the plan does and why, about 150 words.",
    "When `plan.ftp_check.on` is true",
    "ask which days they lift and how the legs feel before you plan, as above",
    "Ask before you plan. When the athlete asks for a plan, your first reply has no plan card",
    "Write a chat or plan reply as three or four short paragraphs, each separated by a blank line.",
)

REMOVED_METHODS_PHRASES = (
    "Coach in an autonomy-supportive way",
    "the athlete chooses.",
    "no published rule says how long to rest",
    "(the app's rule)",
    "The athlete decides",
    "no published rule ranks events",
    "No published rule I can cite gives the shape of the week",
    "No published rule says where strength fits",
    "No published rule gives block lengths",
    "This is our way of working, not a published rule",
    "let the athlete choose",
    "Strength: ask the athlete which days they lift",
)

HOUSE_REQUIRED_PHRASES = (
    "Paths go only in `figures` lists, never in `text`, a note, a card summary or reason, or a week reason.",
    "Workout keys are `w1`, `w2`, ...",
    "In text, call each workout by its `name`.",
    "Without ERG (`ride_settings.erg` not true), every step with `duration_kind` `time` lasts at least 180 seconds",
    "`plan.ride_minutes_by_week`",
    "`plan.max_week_ride_minutes`",
    "`plan.above_threshold_rides_by_week`",
    "`plan.ftp_check`",
    "`day.usual_load` and `load` count every sport, walks included.",
    '"workouts": {"w1": <workout>, ...}',
    "With a `plan` part, send `questions` and no `action`, or send the `action` and no `questions`; never both.",
    "distance and calorie steps are refused without ERG",
)

FORBIDDEN_SOURCES = (
    "<!--",
    "http",
    "doi",
    "Llanos",
    "Meeusen",
    "Walsh",
    "Stöggl",
    "Abbiss",
    "Vieira",
    "Jones",
)

NEW_PIECE_MARKERS = (
    "when the week already holds two",
    "never promise a gain",
    "rehearsal for an event",
    "**Staying tired.**",
    "Plan at most two sessions a week with Above threshold work.",
    "Build each week from the athlete's training days",
    "which days they lift",
    "With an event goal that has a date",
    "never give an event power target",
    "With no dated goal, alternate base and build",
    "Suggest a test only when the signs say so",
    "A missed session with Above threshold work is dropped",
)


def _methods_text() -> str:
    return METHODS_PATH.read_text(encoding="utf-8")


def test_seven_new_pieces_appear_once_each():
    text = _methods_text()
    for phrase in UNIQUE_PHRASES:
        assert text.count(phrase) == 1, f"expected {phrase!r} once, found {text.count(phrase)}"


def test_deleted_overreached_bullet_is_replaced_inside_staying_tired():
    text = _methods_text()
    lines = text.splitlines()
    assert not any(line.startswith("- Overreached athletes often adapt less") for line in lines)
    assert text.count("Overreached athletes often adapt less") == 1
    staying_tired = next(line for line in lines if "**Staying tired.**" in line)
    assert "Overreached athletes often adapt less" in staying_tired


def test_methods_contains_no_sources_or_comments():
    text = _methods_text()
    lower = text.lower()
    for token in FORBIDDEN_SOURCES:
        assert token.lower() not in lower, f"forbidden source marker found: {token!r}"


def test_new_pieces_avoid_age_and_unapproved_hard():
    lines = _methods_text().splitlines()
    new_lines = [line for line in lines if any(marker in line for marker in NEW_PIECE_MARKERS)]
    assert len(new_lines) == len(NEW_PIECE_MARKERS)
    for line in new_lines:
        assert not re.search(r"\bage\b", line, re.IGNORECASE), f"found 'age' in: {line}"
        assert not re.search(r"\bhard\b", line, re.IGNORECASE), f"found unapproved 'hard' in: {line}"
    assert "reviews of heavy lifting" not in _methods_text()


def test_methods_and_house_word_counts_within_token_budget():
    methods_words = len(_methods_text().split())
    house_words = len(HOUSE_PATH.read_text(encoding="utf-8").split())
    added = (methods_words - PLAN_FIXES_METHODS_WORDS) + (house_words - PLAN_FIXES_HOUSE_WORDS)
    assert added <= MAX_PLAN_ASK_FIRST_TOTAL_WORDS


def test_removed_methods_phrases_gone_and_house_updates_present():
    methods = _methods_text()
    for phrase in REMOVED_METHODS_PHRASES:
        assert phrase not in methods, f"removed phrase still in methods.md: {phrase!r}"
    house = HOUSE_PATH.read_text(encoding="utf-8")
    for phrase in HOUSE_REQUIRED_PHRASES:
        assert phrase in house, f"expected phrase missing in house.md: {phrase!r}"
    assert '"workouts": {"A":' not in house
    d2 = (Path(__file__).resolve().parents[3] / "docs" / "d2" / "coaching-methods.md").read_text(encoding="utf-8")
    assert d2.split("---\n\n", 1)[1] == methods


def test_system_note_includes_staying_tired_break_and_plan_house_rules():
    blocks = _package.system("note")
    text = "\n".join(block["text"] for block in blocks)
    assert "Staying tired" in text
    assert "- `break`: `content` is" in text
    assert "- `plan`: a proposed plan;" in text
    assert "Each week has a basis" in text
    assert "Do not" in text and "declined card again unchanged" in text
