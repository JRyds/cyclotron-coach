"""Test that a coach profile proposal with numeric target_value validates and round-trips."""

import json

from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks
from cyclotron.coach._schema import Action


def test_coach_profile_proposal_with_target_value_round_trips(tmp_path, monkeypatch):
    monkeypatch.setenv("CYCLOTRON_DATA_DIR", str(tmp_path))
    from cyclotron.platform import api as platform

    platform.migrate_all()
    athletes.save_profile(1, name="JP", time_zone="Europe/Berlin")

    proposal = {
        "goals": {
            "goals": [
                {
                    "type": "metric",
                    "measure": "ftp",
                    "target": "260 W",
                    "target_value": 260,
                    "by": "2027-06-01",
                    "text": "Reach 260 W FTP",
                }
            ]
        }
    }
    action = Action(
        kind="coach_profile",
        summary="Set FTP goal to 260 W",
        content=json.dumps(proposal),
        reason="Athlete asked to target 260 W.",
    )
    assert _checks.action(action) == []
    athletes.save_coach_profile(1, action.content, "coach", confirmed=True)
    saved = athletes.coach_profile(1)["sections"]["goals"]["goals"][0]
    assert saved["measure"] == "ftp"
    assert saved["target_value"] == 260
    assert saved["target"] == "260 W"
