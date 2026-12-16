"""Guards on cyclotron/coach/methods.md wording, source leakage, token budget and system() output."""

import re
from pathlib import Path

from cyclotron.coach import _package

METHODS_PATH = Path(__file__).resolve().parents[1] / "methods.md"

# Baseline word count of methods.md before the 16 Dec coach-wording edits
# (recorded in docs/reviews/coaching-wording-16-dec.md).
OLD_METHODS_WORDS = 2968
MAX_NET_ADDED_WORDS = 600

UNIQUE_PHRASES = (
    "when the week already holds two",
    "never promise a gain",
    "rehearsal for an event",
    "**Staying tired.**",
    "No published rule I can cite gives the shape of the week",
    "which days they lift",
    "never give an event power target",
    "about two sessions a week with Above threshold work at most",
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
        cleaned = line.replace("next to hard rides", "")
        assert not re.search(r"\bhard\b", cleaned, re.IGNORECASE), f"found unapproved 'hard' in: {line}"


def test_methods_word_count_within_token_budget():
    words = _methods_text().split()
    assert len(words) <= OLD_METHODS_WORDS + MAX_NET_ADDED_WORDS


def test_system_note_includes_staying_tired_and_break_action():
    blocks = _package.system("note")
    text = "\n".join(block["text"] for block in blocks)
    assert "Staying tired" in text
    assert "- `break`: `content` is" in text
