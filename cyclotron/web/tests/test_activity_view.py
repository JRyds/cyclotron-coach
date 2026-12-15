"""The Activity page's ride view (map data, chart, tabs): shown from stored data only, and never crashes on a sport
or an activity without it."""

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.platform import api as platform
from tests import fit_samples


def _add(garmin_id: str, data: bytes, process: bool = True) -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    if process:
        analysis.process(1, aid)
    return aid


def test_ride_shows_figures_chart_tabs_and_map_data(signed_in):
    aid = _add("v1", fit_samples.ride())
    page = signed_in.get(f"/activities/{aid}")
    assert page.status_code == 200
    for words in ("Normalised Power", "Avg Speed", 'id="ride-chart"', "Chart figures", 'id="tab-stats"', 'id="tab-zones"',
                  'id="tab-curve"', 'id="tab-efforts"', "Best power as a table", 'id="ride-data"', 'id="route-map"'):  # fmt: skip
        assert words in page.text, words
    assert "Calories" not in page.text and "Training Effect" not in page.text


@pytest.mark.parametrize("name", ["run_outdoors", "walk_outdoors", "strength", "pool_swim", "multisport"])
def test_other_sports_open(signed_in, name):
    module = fit_samples
    aid = _add(name, getattr(module, name)())
    assert signed_in.get(f"/activities/{aid}").status_code == 200


def test_activity_not_worked_out_yet_still_opens(signed_in):
    aid = _add("v9", fit_samples.ride(), process=False)
    page = signed_in.get(f"/activities/{aid}")
    assert page.status_code == 200 and 'id="ride-chart"' not in page.text
