"""Small files, a house rule (D3 section 1.4, not an outside standard): at most 300 lines per Python file or
template, 150 per api.py. Covers the app, its tests and tools. The stylesheet is v1's and is left out."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKED = [("cyclotron", "*.py"), ("cyclotron", "*.html"), ("tests", "*.py"), ("tools", "*.py")]


def test_files_stay_small():
    big = []
    for folder, pattern in CHECKED:
        for path in (ROOT / folder).rglob(pattern):
            limit = 150 if path.name == "api.py" else 300
            lines = len(path.read_text(encoding="utf-8").splitlines())
            if lines > limit:
                big.append(f"{path.relative_to(ROOT)}: {lines} > {limit}")
    assert big == []
