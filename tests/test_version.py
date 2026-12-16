"""The version shown in Settings and the one in pyproject.toml must agree (JP 16 Dec: it stayed 2.0.5 through
four releases because nothing checked it)."""

import tomllib
from pathlib import Path

from cyclotron.platform import api as platform


def test_version_matches_pyproject():
    project = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8"))
    assert platform.VERSION == project["project"]["version"]
