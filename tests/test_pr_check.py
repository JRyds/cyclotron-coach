"""Table test for the pull request rules check (tools/pr_check.py)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from pr_check import check  # noqa: E402

GOOD = """## Handover files read
- `docs/HANDOFF.md`: roles and milestones
- `docs/TRACKER.md`: every draft and branch with its state
## Test steps
1. Open Home. Expect the figures to show.
## Checks
- [x] Content check done
- [x] Tests pass
- [x] Clicked through
- [x] Layout taken from v1 page: activity_page.html. Compared side by side.
- [x] Visible changes agreed by JP: Home, 12 Dec.
- [x] docs/TRACKER.md updated
## Only JP can judge
1. The Home layout. Why only JP: it is his taste.
"""
CODE, DOCS = ["cyclotron/x.py", "docs/TRACKER.md"], ["docs/notes.md"]
WEB = ["cyclotron/web/x.html", "docs/TRACKER.md"]


def edit(old, new):
    return GOOD.replace(old, new)


CASES = [
    ("good", GOOD, CODE, []),
    ("docs only needs no tracker", GOOD, DOCS, []),
    ("code without tracker", GOOD, ["cyclotron/x.py"], ["TRACKER"]),
    ("workflow change without tracker", GOOD, [".github/workflows/ci.yml"], ["TRACKER"]),
    ("empty body", "", CODE, ["Handover", "Checks", "Only JP"]),
    ("none body", None, CODE, ["Handover", "Checks", "Only JP"]),
    ("unticked box", edit("[x] Tests pass", "[ ] Tests pass"), CODE, ["Box not ticked"]),
    ("box missing", edit("- [x] Tests pass\n", ""), CODE, ["six boxes"]),
    ("layout not filled", edit("activity_page.html", "<v1 template file>"), CODE, ["Fill in: Layout"]),
    ("layout empty", edit("activity_page.html", ""), CODE, ["Fill in: Layout"]),
    ("agreed not filled", edit("Home, 12 Dec", "<where>"), CODE, ["Fill in: Visible"]),
    ("no page changed ok", edit("activity_page.html", "no page changed"), CODE, []),
    (
        "placeholder only",
        edit(
            "- `docs/HANDOFF.md`: roles and milestones\n- `docs/TRACKER.md`: every draft and branch with its state\n",
            "",
        ),
        CODE,
        ["Handover"],
    ),
    ("handoff missing", edit("- `docs/HANDOFF.md`: roles and milestones\n", ""), CODE, ["no line for docs/HANDOFF.md"]),
    (
        "tracker missing",
        edit("- `docs/TRACKER.md`: every draft and branch with its state\n", ""),
        CODE,
        ["no line for docs/TRACKER.md"],
    ),
    (
        "other files named as well",
        edit("## Test steps", "- `docs/gemini/rules.md`: how Gemini works\n## Test steps"),
        CODE,
        [],
    ),
    (
        "test steps missing",
        edit("## Test steps\n1. Open Home. Expect the figures to show.\n", ""),
        CODE,
        ["'Test steps' is missing"],
    ),
    ("test steps not numbered", edit("1. Open Home.", "Open Home."), CODE, ["numbered steps"]),
    ("web change with expect", GOOD, WEB, []),
    ("web change, Expect capital", edit("Expect", "EXPECT"), WEB, []),
    ("web change without expect", edit(" Expect the figures to show.", " Look."), WEB, ["must say what to expect"]),
    ("non-web change without expect", edit(" Expect the figures to show.", " Look."), CODE, []),
    ("no summary", edit("roles and milestones", ""), CODE, ["summary"]),
    ("no why", edit(" Why only JP: it is his taste.", ""), CODE, ["no 'Why'"]),
    ("five items", GOOD + "".join(f"{i}. x why\n" for i in range(2, 6)), CODE, ["1 to 4"]),
    ("no items", edit("1. The Home layout. Why only JP: it is his taste.\n", ""), CODE, ["Only JP"]),
    ("comment ignored", edit("1. The", "<!-- 1. x -->\n1. The"), CODE, []),
]


@pytest.mark.parametrize(("name", "body", "changed", "expect"), CASES, ids=[c[0] for c in CASES])
def test_pr_check(name, body, changed, expect):
    problems = " | ".join(check(body, changed))
    if not expect:
        assert problems == ""
    for fragment in expect:
        assert fragment in problems
