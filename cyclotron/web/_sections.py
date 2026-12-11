"""Settings in v1's final section layout (v1 app/templates/sections.html, JP 11 Dec: the page style is v1's): the list
of sections beside the open one on a laptop; on a phone the list is its own page and a section opens with a back
link. Each section is a partial in templates/settings/; its route builds the context and calls page()."""

from fastapi import Request

from cyclotron.accounts import api as accounts
from cyclotron.web._common import render

SECTIONS = (
    (None, (("numbers", "Your numbers"), ("coach", "Coach settings"), ("profile", "Coach profile"),
            ("rider", "What your rides show"), ("garmin", "Garmin key"), ("log", "Event log"))),
    ("Admin", (("anthropic", "Anthropic key and model"),)),
)  # fmt: skip
NAMES = {slug: name for _, items in SECTIONS for slug, name in items}


def page(request: Request, me: dict, slug: str, list_only: bool = False, **ctx):
    """Settings with section `slug` open (or, with list_only, the section list that a phone shows on its own)."""
    nav = [(group, items) for group, items in SECTIONS if group is None or accounts.is_admin(me["id"])]
    return render(request, "sections.html", me=me, nav=nav, section={"slug": slug, "name": NAMES[slug]},
                  list_only=list_only, **ctx)  # fmt: skip
