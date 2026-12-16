"""Fails a pull request that skips the working rules (project rules 7, 8, 11).

CI runs: python tools/pr_check.py <github event json> <file with changed paths, one per line>
Passes silently for anything that is not a pull request event.
"""

import json
import re
import sys

REQUIRED = ["Handover files read", "Test steps", "Checks", "Only JP can judge"]
HANDOVER = ["docs/HANDOFF.md", "docs/TRACKER.md"]
WEB = "cyclotron/web/"
CODE = re.compile(r"^(cyclotron/|tests/|tools/|\.github/|Dockerfile|entrypoint\.sh|pyproject\.toml|requirements)")
TRACKER = "docs/TRACKER.md"


def sections(body):
    """Split the body on '## ' headings; HTML comments are dropped first."""
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    found, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            found[name] = []
        elif name is not None:
            found[name].append(line)
    return {k: [x for x in v if x.strip()] for k, v in found.items()}


def check(body, changed):
    problems = []
    found = sections(body)
    for name in REQUIRED:
        if not found.get(name):
            problems.append(f"Section '{name}' is missing or empty.")
    handover = [x for x in found.get("Handover files read", []) if x.lstrip().startswith(("-", "*"))]
    if "Handover files read" in found and not handover:
        problems.append("'Handover files read' needs one list line per file read.")
    for line in handover:
        if len(line.split(":", 1)[-1].strip()) < 5 or ":" not in line:
            problems.append(f"Handover line has no one-line summary: {line.strip()}")
    for path in HANDOVER:
        if "Handover files read" in found and not any(path in x for x in handover):
            problems.append(f"'Handover files read' has no line for {path}.")
    steps = [x for x in found.get("Test steps", []) if re.match(r"\s*\d+\. ", x)]
    if "Test steps" in found and not steps:
        problems.append("'Test steps' needs numbered steps: '1. Click this. Expect that.'")
    if any(p.startswith(WEB) for p in changed) and not any("expect" in x.lower() for x in steps):
        problems.append("cyclotron/web/ changed: at least one numbered step under 'Test steps' must say what to expect.")
    boxes = [x for x in found.get("Checks", []) if re.match(r"\s*[-*] \[[ xX]\]", x)]
    if "Checks" in found and len(boxes) < 6:
        problems.append("The six boxes under 'Checks' are missing.")
    for line in boxes:
        m = re.search(r"(Layout taken from v1 page|Visible changes agreed by JP):\s*(.*?)(\.|$)", line)
        if m and (not m.group(2).strip() or m.group(2).lstrip().startswith("<")):
            problems.append(f"Fill in: {m.group(1)}")
    problems += [f"Box not ticked: {re.sub(r'^\s*[-*] \[ \] ', '', x)}" for x in boxes if "[ ]" in x]
    items = [x for x in found.get("Only JP can judge", []) if re.match(r"\s*(\d+\.|[-*]) ", x)]
    if "Only JP can judge" in found:
        if not 1 <= len(items) <= 4:
            problems.append("'Only JP can judge' needs 1 to 4 items.")
        problems += [f"Item has no 'Why': {x.strip()}" for x in items if "why" not in x.lower()]
    if any(CODE.match(p) for p in changed) and TRACKER not in changed:
        problems.append(f"Code changed but {TRACKER} did not.")
    return problems


def main(event_path, changed_path):
    event = json.load(open(event_path, encoding="utf-8"))
    pr = event.get("pull_request")
    if not pr:
        return 0
    changed = [x.strip() for x in open(changed_path, encoding="utf-8") if x.strip()]
    problems = check(pr.get("body"), changed)
    for p in problems:
        print(f"::error::{p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
