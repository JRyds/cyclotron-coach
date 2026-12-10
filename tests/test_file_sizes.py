"""Small files (D3 section 1.4): at most 300 lines per Python file, 150 per api.py."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "cyclotron"


def test_files_stay_small():
    big = []
    for path in ROOT.rglob("*.py"):
        limit = 150 if path.name == "api.py" else 300
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > limit:
            big.append(f"{path.relative_to(ROOT)}: {lines} > {limit}")
    assert big == []
