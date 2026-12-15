"""The seven Activity page extras (docs/gemini/task-activity-page-extras.md), one test group per item."""

import re

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.platform import api as platform
from tests import fit_samples


def _add(garmin_id: str, data: bytes) -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    analysis.process(1, aid)
    return aid


def _back(page: str) -> tuple[str, str]:
    found = re.search(r'<a class="back-link" href="([^"]+)">(?:<svg.*?</svg>)?([^<]+)</a>', page, re.S)
    return found.group(1).replace("&amp;", "&"), found.group(2)


# (e) Calendar back link
def test_back_link_says_calendar_when_opened_from_the_calendar(signed_in):
    aid = _add("e1", fit_samples.ride())
    assert _back(signed_in.get(f"/activities/{aid}").text) == ("/activities", "Activities")
    href, label = _back(signed_in.get(f"/activities/{aid}?from=calendar").text)
    assert label == "Calendar" and href.startswith("/calendar?view=month&date=")
    assert _back(signed_in.get(f"/activities/{aid}?from=elsewhere").text) == ("/activities", "Activities")


# (d) Left/right pedal balance
def test_lr_balance_shows_when_recorded_and_is_blank_when_not(signed_in):
    aid = _add("d1", fit_samples.ride())  # recorded as 51 % right
    assert "L/R Balance" in signed_in.get(f"/activities/{aid}").text
    assert "49% L / 51% R" in signed_in.get(f"/activities/{aid}").text
    plain = _add("d2", fit_samples.ride_from([150] * 600, [120] * 600))  # no balance in this file
    assert "L/R Balance" not in signed_in.get(f"/activities/{plain}").text
