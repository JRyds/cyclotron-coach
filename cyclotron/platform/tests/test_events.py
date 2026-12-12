import pytest

from cyclotron.platform import api


def test_log_keeps_athletes_apart_and_refuses_unknown_kinds():
    api.log(1, "health", "ok", "morning done", "sync")
    api.log(2, "health", "warning", "no sleep yet", "sync")
    assert [e["text"] for e in api.recent(1)] == ["morning done"]
    with pytest.raises(ValueError):
        api.log(1, "nonsense", "ok", "x")
    with pytest.raises(ValueError):
        api.log(1, "health", "fine", "x")


def test_secrets_round_trip_and_wrong_key_gives_none(data_dir):
    token = api.encrypt("garmin-key")
    assert token != "garmin-key" and api.decrypt(token) == "garmin-key"
    (data_dir / "encryption.key").unlink()
    assert api.decrypt(token) is None
    assert len(api.session_secret()) == 64
