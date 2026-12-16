"""The pages end to end with FastAPI's test client: sign-up, first-login setup, Home, Activities and the activity
page. Garmin and the coach are stood in for at their interfaces; nothing leaves the machine."""

from datetime import UTC, date, datetime

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.platform import api as platform
from cyclotron.web.tests.conftest import post, token
from tests import fit_samples


def test_login_needed_and_first_account_signs_up(client):
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert "Create an account" in client.get("/login").text  # no account yet: sign-up first


def test_forms_without_the_token_are_refused(client):
    assert client.post("/login", data={"username": "x", "password": "y"}).status_code == 403


def test_home_shows_its_parts_with_no_data_yet(signed_in):
    page = signed_in.get("/")
    assert page.status_code == 200
    for words in ("For you", "Last night", "Your figures", "Intensity mix", "Latest activities",
                  "No data from Garmin", "74.0", "Finish setup"):  # fmt: skip
        assert words in page.text


def ride() -> int:
    path = platform.data_path() / "fit/1/1.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, "1", "fit/1/1.fit", {})
    analysis.process(1, aid)
    return aid


def test_activity_page_asks_what_you_set_out_to_do_then_coaches(signed_in, monkeypatch):
    aid = ride()
    page = signed_in.get(f"/activities/{aid}")
    assert "Save and get coaching" in page.text and "Open in Garmin Connect" in page.text
    assert "What did you set out to do?" in page.text and "Critical power test" in page.text
    post(signed_in, f"/activities/{aid}/input", {"intent": "test", "test": "test_cp", "rpe": "6"}, f"/activities/{aid}")
    assert activities.get_input(1, aid)["label"] == "test_cp"
    page = signed_in.get(f"/activities/{aid}")
    assert "Save and get coaching" in page.text
    called = []
    monkeypatch.setattr(coach, "start", lambda athlete_id, activity_id: called.append(activity_id) or "note")
    post(signed_in, f"/activities/{aid}/input", {"intent": "unstructured", "rpe": "7"}, f"/activities/{aid}")
    assert called == []  # plain Save doesn't coach
    post(signed_in, f"/activities/{aid}/input", {"intent": "unstructured", "then": "coach"}, f"/activities/{aid}")
    assert called == [aid]  # one step: saved and coached
    listing = signed_in.get("/activities")
    assert listing.status_code == 200 and f"/activities/{aid}" in listing.text


def test_coach_paused_shows_its_reason(signed_in, monkeypatch):
    aid = ride()
    page = post(
        signed_in, f"/activities/{aid}/input", {"intent": "unstructured", "then": "coach"}, f"/activities/{aid}"
    )
    assert "Anthropic key" in page.text  # no key saved: the coach says so and nothing breaks


def test_settings_and_coach_pages_open(signed_in):
    page = signed_in.get("/settings").text  # v1's section list beside Your numbers
    assert "Anthropic key and model" in page and "Event log" in page  # the first account is admin
    assert "Garmin key saved" in signed_in.get("/settings/garmin").text
    for slug in ("coach", "profile", "rider", "log", "anthropic", "numbers"):
        assert signed_in.get(f"/settings/{slug}").status_code == 200
    assert signed_in.get("/coach").status_code == 200
    assert signed_in.get("/healthz").json() == {"ok": True, "data_dir_writable": True}


def test_profile_form_saves_the_mix_and_shows_it_again(signed_in):
    data = {"first": "1", "intensity_mix": "pyramidal", "company": "solo", "day_Monday": "1", "day_Saturday": "1",
            "long_day": "Saturday", "bike0": "Roubaix", "bike0_power": "yes", "bike1": "Tarmac", "bike2": "Gravel",
            "no_injuries": "1", "goal0_type": "general", "goal0_text": "Ride stronger", "goal1_type": "event",
            "goal1_text": "Mallorca 312", "input_level": "suggestions", "other0": "Strength work",
            "other0_notes": "twice a week", "other1": "Walking"}  # fmt: skip
    page = post(signed_in, "/settings/profile", data, "/setup/profile")
    assert "Finish setup" not in page.text and "No mix chosen" not in page.text  # back on Home with the mix set
    again = signed_in.get("/settings/profile").text
    assert 'value="pyramidal" selected' in again and "Roubaix" in again and "Strength work" in again
    assert "Gravel" in again and "Mallorca 312" in again and "twice a week" in again  # no cap on the lists
    assert 'name="bike3"' in again and 'name="goal2_text"' in again  # one empty row to add another
    assert "Reviews only: reviews your rides" in again  # every option explained


def test_sign_up_closes_itself_at_the_second_account(signed_in):
    signed_in.post("/logout", data={"csrf_token": token(signed_in.get("/"))})
    post(signed_in, "/signup", {"username": "sofia", "password": "another long pass 2", "again": "another long pass 2"},
         "/signup")  # fmt: skip
    signed_in.post("/logout", data={"csrf_token": token(signed_in.get("/setup"))})
    assert signed_in.get("/signup", follow_redirects=False).status_code in (302, 303, 307)


def test_open_questions_show_once_with_why_asked(signed_in, monkeypatch):
    aid = ride()
    activities.set_input(1, aid, label="unstructured")
    q = {"id": 7, "kind": "question", "role": "coach", "text": "Was the stop planned?", "paired": False, "open": True,
         "answer": None, "body": {"changes": "how the second hour reads"}, "actions": [], "package_id": None}  # fmt: skip
    found = {"id": 1, "messages": [q], "questions": [q], "has_note": False, "note_stale": False, "note_due": False}
    monkeypatch.setattr(coach, "thread", lambda athlete_id, activity_id=None, thread_id=None: found)
    monkeypatch.setattr(coach, "seen", lambda athlete_id, thread_id: None)
    page = signed_in.get(f"/activities/{aid}").text
    assert page.count("Was the stop planned?") == 1 and "asking: how the second hour reads" in page


def _sign_up(client):
    post(
        client, "/signup", {"username": "jp", "password": "a long password 1", "again": "a long password 1"}, "/signup"
    )


def _setup_data(**extra):
    base = {
        "name": "JP",
        "time_zone": "Europe/Berlin",
        "sex": "male",
        "birth_date": "1980-05-01",
        "ftp": "250",
        "max_hr": "185",
        "garmin_key": "garmin-key",
    }
    return {**base, **extra}


def test_setup_weight_decimal_and_garmin_weigh_in_supersedes(client):
    _sign_up(client)
    setup_html = client.get("/setup").text
    assert "Once only." not in setup_html and "until Garmin sends a weigh-in" not in setup_html
    assert 'name="weight"' in setup_html and "required" in setup_html

    page = post(client, "/setup", _setup_data(weight="72,5"), "/setup")
    assert "About your riding" in page.text
    today = date.today()
    rows = athletes.history(1, "weight")
    assert len(rows) == 1
    assert rows[0]["value"] == 72.5
    assert rows[0]["source"] == "onboarding"
    assert rows[0]["valid_from"] == today.isoformat()
    assert athletes.values_on(1, today)["weight"]["value"] == 72.5
    history = client.get("/history/weight").text
    assert "72.5" in history and "any weight you entered at setup" in history
    assert "Never typed in here" not in history

    # A Garmin weigh-in on the same day supersedes the onboarding weight
    ts_ms = int(datetime(today.year, today.month, today.day, 7, 30, tzinfo=UTC).timestamp() * 1000)
    response = {
        "dailyWeightSummaries": [
            {"allWeightMetrics": [{"calendarDate": today.isoformat(), "timestampGMT": ts_ms, "weight": 71800}]}
        ]
    }
    assert athletes.store_weigh_ins(1, response) == 1
    current = athletes.values_on(1, today)["weight"]
    assert current["value"] == 71.8
    assert current["source"] == "weigh_in"


def test_setup_weight_empty_and_invalid(client):
    _sign_up(client)
    # Invalid weight shows an error, preserves typed values, and does not complete setup
    bad = post(client, "/setup", _setup_data(weight="abc"), "/setup")
    assert "Weight:" in bad.text
    assert 'value="JP"' in bad.text
    assert 'value="250"' in bad.text
    assert athletes.history(1, "weight") == []
    assert athletes.profile(1) is None

    # Empty weight is rejected (weight is required)
    empty = post(client, "/setup", _setup_data(weight=""), "/setup")
    assert "Weight:" in empty.text
    assert athletes.history(1, "weight") == []
