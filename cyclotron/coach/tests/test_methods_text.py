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
# - plan-workout-wording adds the <workout> format and worked JSON example to house.md (+236 words -> 984, cap +260).
OLD_METHODS_WORDS = 3515
MAX_SLICE2_METHODS_WORDS = 130
SLICE3_HOUSE_WORDS = 748
MAX_WORKOUT_WORDING_HOUSE_WORDS = 260

UNIQUE_PHRASES = (
    "when the week already holds two",
    "never promise a gain",
    "rehearsal for an event",
    "**Staying tired.**",
    "No published rule I can cite gives the shape of the week",
    "which days they lift",
    "never give an event power target",
    "about two sessions a week with Above threshold work at most",
    "With no dated goal, alternate base and build",
    "Suggest a test only when the signs say so",
    "A missed session with Above threshold work is dropped",
    "next to rides with Above threshold work",
    "a review of heavy lifting",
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
    "about two sessions a week with Above threshold work at most",
    "No published rule I can cite gives the shape of the week",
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
    assert methods_words <= OLD_METHODS_WORDS + MAX_SLICE2_METHODS_WORDS
    assert house_words <= SLICE3_HOUSE_WORDS + MAX_WORKOUT_WORDING_HOUSE_WORDS


def test_system_note_includes_staying_tired_break_and_plan_house_rules():
    blocks = _package.system("note")
    text = "\n".join(block["text"] for block in blocks)
    assert "Staying tired" in text
    assert "- `break`: `content` is" in text
    assert "- `plan`: a proposed plan;" in text
    assert "Each week has a basis" in text
    assert "Do not" in text and "declined card again unchanged" in text
