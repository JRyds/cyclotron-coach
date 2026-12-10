"""Every v1 constant the annex carries exists in its v2 module with v1's value (D3 section 1.5).

Reads Part D of docs/d2/v1-rules-carried.md (the values) and Part D of docs/d3/traceability.md (the
owning module and release). A module is checked once it is in BUILT; the list grows as modules land
and holds all 15 at release 2.0.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILT = {
    "platform",
    "accounts",
    "settings",
    "athletes",
    "science",
    "fit",
    "garmin",
    "health",
    "activities",
    "analysis",
    "trends",
}

# Deliberate differences, each with its reason. Nothing else may differ.
DIFFERENT = {
    ("migrations/__init__.py", "FOLDER"): "v2 keeps one migrations folder per module, so this is the folder's name",
    ("migrations/__init__.py", "FILE_NAME"): "v2 steps are SQL only; v1's Python steps rebuilt v1's schema",
    ("profile.py", "MIXES"): "the list moved from v1 intensity.py to science (D3 section 1.1); same value",
    ("tools/fit_profile.py", "OUT"): "v1's developer tool that wrote a FIT reference page; no screen or figure uses it",
    ("metrics.py", "BEST_EFFORT_SECONDS"): "v1's 18 durations plus 3, 7 and 12 minutes (annex Part B 3)",
    ("onboarding.py", "NUMBER_INPUTS"): "no weight on the form: weight comes from Garmin weigh-ins (JP, 10 Dec)",
    ("fit_store.py", "FIT_READER_VERSION"): "v2's reader is new and counts from 1 (fit READER_VERSION)",
    ("fit_store.py", "_FIT_EPOCH"): "the same value lives in fit/_read.py, which reads the files",
    ("garmin_figures.py", "SUMMARY_KEYS"): "only moving time, food and drink carried; no Garmin estimates (C.2.7)",
    ("garmin_figures.py", "WHOLE"): "its three figures are Garmin estimates v2 doesn't keep (annex C.2.7)",
    ("garmin_figures.py", "TEXT"): "Training Effect label is a Garmin estimate v2 doesn't keep (annex C.2.7)",
    ("garmin_figures.py", "KILOJOULES"): "food is the one figure shown in kJ: activities food_kj()",
    ("activity_store.py", "STEADY_VI"): "the same value lives in science (_aerobic.py), which works out EF",
    ("coach_timeline.py", "FIELDS"): "the same dict; v1's timeline module is v2's science module",
    ("intensity.py", "BANDS"): "v1's intensity.py is copied whole into science (_intensity.py); same value",
    ("intensity.py", "RANGES"): "v1's intensity.py is copied whole into science (_intensity.py); same value",
    ("intensity.py", "SHIFT_POINTS"): "v1's intensity.py is copied whole into science (_intensity.py); same value",
    ("trends.py", "BREAK_KINDS"): "v1's three kinds plus illness: D4's action card marks days as break or illness",
    ("processing.py", "PROCESSING_VERSION"): "v2's first processing version is 4, after v1's 1-3",
}

ROW = re.compile(r"^\| (\d+) \| `([A-Z0-9_]+)` \| `(.*)` \| .*\|$")


def annex_values() -> dict[tuple[str, str], str]:
    text = (ROOT / "docs/d2/v1-rules-carried.md").read_text(encoding="utf-8")
    part_d = text.split("## Part D.")[1].split("\n## Part E")[0]
    found, current = {}, None
    for line in part_d.splitlines():
        if line.startswith("### `"):
            current = line[5:].split("`")[0]
        match = ROW.match(line)
        if match and current:
            found[(current, match.group(2))] = match.group(3).replace("\\|", "|")
    return found


def carried_rows() -> list[tuple[str, str, str]]:
    text = (ROOT / "docs/d3/traceability.md").read_text(encoding="utf-8")
    part_d = text.split("## Annex Part D")[1].split("\n## Annex Part E")[0]
    rows = []
    for line in part_d.splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 6 and cells[4].startswith("2.0") and "seed data" not in cells[4] and cells[2].startswith("`"):
            rows.append((cells[0], cells[2].strip("`"), cells[3]))
    return rows


def v2_constants(module: str) -> dict[str, list[ast.expr]]:
    """Every module-level assignment by name; a name may be defined in more than one private file."""
    found: dict[str, list[ast.expr]] = {}
    for path in (ROOT / "cyclotron" / module).rglob("*.py"):
        if "tests" in path.parts:
            continue
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
            for target in targets:
                if isinstance(target, ast.Name) and node.value is not None:
                    found.setdefault(target.id, []).append(node.value)
                elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):  # A, B = 0, 6
                    for name, value in zip(target.elts, node.value.elts, strict=False):
                        if isinstance(name, ast.Name):
                            found.setdefault(name.id, []).append(value)
    return found


def _value(node: ast.expr):
    """The value of a constant expression (literals and arithmetic such as 2**14); names are refused."""
    if any(isinstance(n, ast.Name | ast.Call | ast.Attribute) for n in ast.walk(node)):
        raise ValueError("not a constant expression")
    return eval(compile(ast.Expression(node), "<annex>", "eval"), {"__builtins__": {}})  # noqa: S307


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text).rstrip(",")


def without_comments(text: str) -> str:
    """The annex flattens v1's values onto one line, so a v1 comment runs up to the closing bracket."""
    text = re.sub(r"#[^\n\"]*?(?=\s*\")", "", text)  # a comment before the next string
    return re.sub(r"#[^\n]*?(?=(\s*[\]\)}])+\s*$)", "", text)


def same(v2: ast.expr, v1_text: str) -> bool:
    v1_text = without_comments(v1_text)
    try:
        return _value(v2) == _value(ast.parse(v1_text, mode="eval").body)
    except (ValueError, SyntaxError, TypeError):
        try:
            v1_text = ast.unparse(ast.parse(v1_text, mode="eval"))
        except SyntaxError:
            pass
        return _squash(ast.unparse(v2)) == _squash(v1_text)


def test_every_carried_constant_has_v1s_value():
    values, problems, checked = annex_values(), [], 0
    for v1_file, name, module in carried_rows():
        if module not in BUILT or (v1_file, name) in DIFFERENT:
            continue
        constants = v2_constants(module)
        checked += 1
        if name not in constants:
            problems.append(f"{module}: {name} (v1 {v1_file}) is missing")
        elif not any(same(found, values[(v1_file, name)]) for found in constants[name]):
            problems.append(f"{module}: {name} (v1 {v1_file}) differs from v1's {values[(v1_file, name)]}")
    assert checked and problems == []
