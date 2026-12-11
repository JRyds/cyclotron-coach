"""The coach flow with a fake Anthropic client: check, questions, answers, note, replies, cards and Home's lines
(D3 section 7.1). No call leaves the machine."""

from contextlib import contextmanager
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import _client, _package, _schema, api
from cyclotron.platform import api as platform
from cyclotron.settings import api as settings
from cyclotron.trends import api as trends
from tests import fit_samples

DAY = date(2026, 1, 5)
ROOT = Path(__file__).resolve().parents[3]


class Fake:
    """Hands out the queued replies in order and keeps what each call was sent."""

    def __init__(self):
        self.replies, self.sent = [], []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self.stream))

    @contextmanager
    def stream(self, **kwargs):
        self.sent.append(kwargs)
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        usage = SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=0,
                                cache_creation_input_tokens=100)  # fmt: skip
        yield SimpleNamespace(get_final_message=lambda: SimpleNamespace(usage=usage, stop_reason="end_turn",
                                                                        parsed_output=item))  # fmt: skip


@pytest.fixture
def fake(monkeypatch):
    f = Fake()
    monkeypatch.setattr(_client, "client", lambda key: f)
    settings.set("anthropic_key", "sk-test")
    return f


@pytest.fixture
def ride():
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    athletes.add_value(1, "ftp", 200, "onboarding", DAY)
    athletes.add_value(1, "max_hr", 186, "onboarding", DAY)
    path = platform.data_path() / "fit/1/1.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, "1", "fit/1/1.fit", {})
    analysis.process(1, aid)
    return aid


def note(**extra) -> _schema.Note:
    section = _schema.Section(title="Steady", group="Aerobic", body="Held.", figures=["ride.cycling.np_w"])
    return _schema.Note(headline="Steady ride", opening="It held.", summary="An endurance ride.",
                        sections=[section], conditions="Came in fresh.", **extra)  # fmt: skip


def test_what_you_set_out_to_do_is_optional(fake, ride):
    assert api.why_not(1, activities.get(1, ride)) is None  # nothing to answer first (JP 11 Dec)


def test_questions_then_answers_then_note(fake, ride):
    activities.set_input(1, ride, label="unstructured")
    fake.replies = [_schema.Check(questions=[_schema.Question(question="Why the stop?", changes="pacing")]),
                    note()]  # fmt: skip
    assert api.start(1, ride) == "questions"
    t = api.thread(1, activity_id=ride)
    (q,) = t["questions"]
    api.answer(1, ride, {q["id"]: "A puncture"})
    t = api.thread(1, activity_id=ride)
    assert t["has_note"] and not t["note_stale"] and t["questions"] == []
    assert [m["kind"] for m in t["messages"]] == ["question", "answer", "note"]
    assert t["messages"][0]["answer"]["text"] == "A puncture" and t["messages"][1]["paired"]  # shown as a pair
    sent = fake.sent[1]
    assert sent["model"] == "claude-opus-5-5" and sent["output_config"] == {"effort": "high"}
    assert sent["fallbacks"] == "default" and sent["thinking"] == {"type": "adaptive"}
    assert (
        sent["system"][0]["cache_control"]
        and [b.get("cache_control") for b in sent["messages"][0]["content"]][:2] == [{"type": "ephemeral"}] * 2
    )
    assert "A puncture" in sent["messages"][0]["content"][2]["text"]
    activities.set_input(1, ride, notes="Felt tired")
    assert api.thread(1, activity_id=ride)["note_stale"]


def test_a_bad_reply_is_retried_once_then_nothing_saved(fake, ride):
    activities.set_input(1, ride, label="unstructured")
    bad = note()
    bad.sections[0].figures = ["ride.cycling.made_up"]
    fake.replies = [_schema.Check(note=bad), _schema.Check(note=note())]
    assert api.start(1, ride) == "note"
    assert len(fake.sent) == 2
    assert "refused your last reply" in fake.sent[1]["messages"][-1]["content"][-1]["text"]  # told what was wrong
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError, match="made_up"):  # the page says which check failed
        api.write_again(1, ride)
    assert [m["kind"] for m in api.thread(1, activity_id=ride)["messages"]] == ["note"]


def test_prefixed_paths_count_and_a_failed_note_after_answers_is_written_next(fake, ride):
    activities.set_input(1, ride, label="unstructured")
    fake.replies = [_schema.Check(questions=[_schema.Question(question="Why the stop?", changes="pacing")]),
                    Exception("network down")]  # fmt: skip
    api.start(1, ride)
    (q,) = api.thread(1, activity_id=ride)["questions"]
    with pytest.raises(Exception, match="network"):
        api.answer(1, ride, {q["id"]: "A puncture"})
    t = api.thread(1, activity_id=ride)
    assert t["note_due"] and not t["questions"]  # answers kept; the page offers Write the note
    fixed = note()
    fixed.sections[0].figures = ["package.ride.cycling.np_w"]
    fake.replies = [fixed]
    assert api.start(1, ride) == "note"  # writes the note from the saved answers, no second check
    assert not api.thread(1, activity_id=ride)["note_due"]


def test_reply_can_rewrite_the_note_and_offer_a_card(fake, ride):
    activities.set_input(1, ride, label="unstructured")
    fake.replies = [_schema.Check(note=note())]
    api.start(1, ride)
    card = _schema.Action(kind="Coach_Profile", summary="Add the niggle", reason="You said so",
                          content='{"injuries": {"items": [{"name": "Left knee", "status": "current"}]}}')  # fmt: skip
    fake.replies = [_schema.Reply(text="Noted.", note=note(), action=card)]
    api.reply(1, ride, "My left knee hurt")
    t = api.thread(1, activity_id=ride)
    notes = [m for m in t["messages"] if m["kind"] == "note"]
    assert [n["note_version"] for n in notes] == [1, 2] and notes[0]["stale"] and not notes[1]["stale"]
    (action,) = [a for m in t["messages"] for a in m["actions"]]
    assert action["kind"] == "coach_profile" and api.decide(1, action["id"], accept=True)
    assert "injuries" in athletes.coach_profile(1)["sections"]
    assert not api.decide(1, action["id"], accept=True)  # decided once


def test_chat_card_sets_the_intensity_mix(fake, ride, monkeypatch):
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    card = _schema.Action(kind="intensity_mix", summary="Pyramidal", reason="Fits", content='{"mix": "pyramidal"}')
    fake.replies = [_schema.Reply(text="Pyramidal suits you.", figures=["day"], action=card)]
    thread_id = api.chat(1, "Which mix?")
    (m,) = [m for m in api.thread(1, thread_id=thread_id)["messages"] if m["role"] == "coach"]
    api.decide(1, m["actions"][0]["id"], accept=True)
    assert athletes.profile(1)["intensity_mix"] == "pyramidal"


def test_credit_run_out_pauses_the_coach(fake, ride):
    activities.set_input(1, ride, label="unstructured")
    response = httpx.Response(402, request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    fake.replies = [anthropic.APIStatusError("no credit", response=response,
                                             body={"error": {"message": "Your credit balance is too low"}})]  # fmt: skip
    with pytest.raises(api.CoachPaused, match="credit"):
        api.start(1, ride)
    assert "credit" in api.paused_reason()
    fake.replies = [_schema.Check(note=note())]
    api.start(1, ride)
    assert api.paused_reason() is None


def test_no_key_means_no_call(ride):
    activities.set_input(1, ride, label="unstructured")
    with pytest.raises(api.CoachPaused, match="Anthropic key"):
        api.start(1, ride)


def test_home_lists_ready_rides_and_notes_until_seen(fake, ride, monkeypatch):
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    assert [n["kind"] for n in api.needs_you(1)] == ["ready"]
    activities.set_input(1, ride, label="unstructured")
    fake.replies = [_schema.Check(note=note())]
    api.start(1, ride)
    (line,) = api.needs_you(1)
    assert line["kind"] == "note"
    api.seen(1, line["thread_id"])
    assert api.needs_you(1) == []


def test_package_is_the_same_bytes_when_nothing_changed(ride):
    item = activities.get(1, ride)
    first = _package.request(1, DAY, _package.activity_package(1, item), [], "check")
    assert first == _package.request(1, DAY, _package.activity_package(1, item), [], "check")


def test_schemas_fit_structured_output_limits():
    def counts(node, out):
        if isinstance(node, dict):
            props, required = node.get("properties") or {}, set(node.get("required", []))
            out[0] += sum(1 for k in props if k not in required)
            out[1] += sum(1 for v in props.values() if "anyOf" in v)
            for v in node.values():
                counts(v, out)
        elif isinstance(node, list):
            for v in node:
                counts(v, out)
        return out

    for shape in (_schema.Check, _schema.Note, _schema.Reply):
        optional, unions = counts(shape.model_json_schema(), [0, 0])
        assert optional <= _client.MAX_OPTIONAL and unions <= _client.MAX_UNIONS


def test_methods_text_is_d2s():
    d2 = (ROOT / "docs/d2/coaching-methods.md").read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
    assert (ROOT / "cyclotron/coach/methods.md").read_text(encoding="utf-8").strip() == d2


def test_near_miss_profile_sections_and_feel_words_and_tidy_tables():
    from cyclotron.activities import api as activities_api
    from cyclotron.coach import _checks, _conditions

    card = _schema.Action(
        kind="coach_profile", summary="s", reason="r", content='{"Injuries and niggles": {"none": true}}'
    )
    assert _checks.action(card) == [] and list(card.content) == ["injuries"]
    assert activities_api.feel_name(25) == "Weak" and activities_api.feel_name(60) == "Normal"
    laps = {"laps": [{"total_timer_time_s": 240.677, "total_distance_m": 1459.37, "avg_power_w": 127.4}]}
    t = _conditions.placed(laps, {"sections": [{"table": "laps"}]})["laps"]
    assert t["heads"][:3] == ["Lap", "Time", "Distance km"] and t["rows"][0][:4] == [1, "4:01", "1.46", 127]


def test_home_asks_only_about_ended_breaks_since_sign_up(monkeypatch):
    found = [{"id": i, "found_by": "cyclotron", "answered_utc": None, "start_date": s, "end_date": e}
             for i, (s, e) in enumerate([("2026-10-20", "2026-11-23"), ("2026-12-02", "2026-12-08"),
                                         ("2026-12-09", "2026-12-11")], 1)]  # fmt: skip
    monkeypatch.setattr(trends, "breaks", lambda a: found)
    monkeypatch.setattr(athletes, "profile", lambda a: {"onboarded_utc": "2026-12-01T10:00:00Z"})
    monkeypatch.setattr(_package, "today", lambda a: date(2026, 12, 11))
    assert [n["break_id"] for n in api.needs_you(1) if n["kind"] == "break"] == [2]  # before sign-up, still going
