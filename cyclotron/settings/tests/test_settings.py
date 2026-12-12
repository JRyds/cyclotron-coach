import sqlite3

from cyclotron.platform import api as platform
from cyclotron.settings import api


def test_settings_round_trip_and_key_is_encrypted():
    assert api.get("coach_model", "default") == "default"
    api.set("coach_model", "claude-sonnet-5-5")
    api.set("anthropic_key", "sk-ant-secret")
    assert api.get("coach_model") == "claude-sonnet-5-5" and api.anthropic_key() == "sk-ant-secret"
    raw = sqlite3.connect(platform.data_path() / "cyclotron.db").execute("SELECT * FROM settings_values").fetchall()
    assert "sk-ant-secret" not in repr(raw)
    api.set("coach_model", None)
    assert api.get("coach_model") is None
