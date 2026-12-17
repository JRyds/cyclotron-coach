"""The coach profile as a plain form (JP, 10 Dec: the setup questions are determinate, so no coach call): at first
login after the setup form, and later in Settings as What the coach knows. No tokens are spent here."""

import re

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.science import api as science
from cyclotron.web import _sections
from cyclotron.web._common import HELP, flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
DAYS = athletes.DAYS
# Bikes, injuries, goals and other activities have no cap (v1): the form shows each saved one plus one empty row
# to add another, and a saved row cleared of its name is removed.
CHOICES = {
    "company": athletes.COMPANY,
    "style": athletes.STYLES,
    "intensity_mix": science.MIXES,
    "goal_type": ("general", "event", "metric"),
}
MEASURES = {**athletes.MEASURES, "watts_at_z2": "Watts at the middle of Power Z2"}  # the form names the zone fully


def _rows(f: dict, prefix: str) -> list[int]:
    """The row numbers the form sent for a repeated group (bike0, bike1, ...), in order."""
    found = (re.match(rf"{prefix}(\d+)(?:_|$)", k) for k in f)
    return sorted({int(m.group(1)) for m in found if m})


def _goal(f: dict, n: int) -> dict:
    goal = {"type": f.get(f"goal{n}_type") or "general", "measure": f.get(f"goal{n}_measure") or None,
            "target": f.get(f"goal{n}_target", ""), "target_value": f.get(f"goal{n}_target_value") or None,
            "by": f.get(f"goal{n}_by") or None, "text": f.get(f"goal{n}_text", "")}  # fmt: skip
    if goal["type"] != "metric":
        goal["measure"] = None
        goal["target_value"] = None
    return goal


def sections(form: dict) -> dict:
    """The form's answers as coach profile sections, in the shapes athletes checks."""
    f = {k: str(v).strip() for k, v in form.items()}
    bikes = [{"name": f[f"bike{n}"], "power_meter": f.get(f"bike{n}_power") == "yes",
              "notes": f.get(f"bike{n}_notes", ""), "fit": f.get(f"bike{n}_fit", "")}
             for n in _rows(f, "bike") if f.get(f"bike{n}")]  # fmt: skip
    has_injuries = f.get("has_injuries") or ""
    if has_injuries == "no":
        injuries, no_injuries = [], True
    else:
        injuries = [{"area": f[f"injury{n}"], "status": f.get(f"injury{n}_status") or "current",
                     "notes": f.get(f"injury{n}_notes", "")} for n in _rows(f, "injury") if f.get(f"injury{n}")]  # fmt: skip
        no_injuries = False if has_injuries == "yes" else (f.get("no_injuries") == "1" and not injuries)
    goals = [g for g in (_goal(f, n) for n in _rows(f, "goal") if f"goal{n}_type" in f or f"goal{n}_text" in f)
             if g["text"] or g["target"] or g["measure"] or g["target_value"]]  # fmt: skip
    others = []
    for n in _rows(f, "other"):
        name = f.get(f"other{n}")
        if not name:
            continue
        if len(name) > 60:
            raise ValueError("Other activity name must be up to 60 characters.")
        others.append({"name": name, "notes": f.get(f"other{n}_notes", "")})
    out = {
        "background": f.get("background", ""),
        "current_training": {"company": f.get("company") or None, "notes": f.get("current_notes", "")},
        "availability": {"days": [d for d in DAYS if f.get(f"day_{d}") == "1"], "long_day": f.get("long_day") or None},
        "indoor_setup": {"trainer": f.get("trainer", ""), "power_source": f.get("power_source", ""),
                         "erg": {"yes": True, "no": False}.get(f.get("erg", ""))},
        "kit": {"bikes": bikes},
        "injuries": {"injuries": injuries, "none": no_injuries, "notes": f.get("injury_notes", "")},
        "training_preferences": {"style": f.get("style") or None, "intensity_mix": f.get("intensity_mix") or None,
                                 "notes": f.get("preference_notes", "")},
        "other_activities": {"activities": others},
        "goals": {"goals": goals},
        "biomechanics": f.get("biomechanics", ""),
        "notes": f.get("notes", ""),
        "coach_settings": {k: f[k] for k in ("input_level", "detail", "encouragement") if f.get(k)},
    }  # fmt: skip
    return out


def flat(p: dict, settings: dict) -> dict:
    """The stored profile as the form's field values (the reverse of sections())."""
    v: dict = {k: (p.get(k) or {}).get("text", "") for k in ("background", "biomechanics", "notes")}
    ct, ind, tp = p.get("current_training") or {}, p.get("indoor_setup") or {}, p.get("training_preferences") or {}
    v |= {"company": ct.get("company") or "", "current_notes": ct.get("notes", ""), "trainer": ind.get("trainer", ""),
          "power_source": ind.get("power_source", ""), "erg": {True: "yes", False: "no"}.get(ind.get("erg"), ""),
          "style": tp.get("style") or "", "intensity_mix": tp.get("intensity_mix") or "",
          "preference_notes": tp.get("notes", "")}  # fmt: skip
    for d in (p.get("availability") or {}).get("days", []):
        v[f"day_{d}"] = "1"
    v["long_day"] = (p.get("availability") or {}).get("long_day") or ""
    bikes = (p.get("kit") or {}).get("bikes", [])
    for n, b in enumerate(bikes):
        v |= {f"bike{n}": b["name"], f"bike{n}_power": "yes" if b.get("power_meter") else "no",
              f"bike{n}_notes": b.get("notes", ""), f"bike{n}_fit": b.get("fit", "")}  # fmt: skip
    inj = p.get("injuries") or {}
    inj_list = inj.get("injuries", [])
    for n, i in enumerate(inj_list):
        v |= {f"injury{n}": i["area"], f"injury{n}_status": i["status"], f"injury{n}_notes": i.get("notes", "")}
    has_inj = "no" if inj.get("none") else ("yes" if inj_list else "")
    v |= {"has_injuries": has_inj, "no_injuries": "1" if inj.get("none") else "", "injury_notes": inj.get("notes", "")}
    others = (p.get("other_activities") or {}).get("activities", [])
    for n, a in enumerate(others):
        v |= {f"other{n}": a["name"], f"other{n}_notes": a.get("notes", "")}
    goals = (p.get("goals") or {}).get("goals", [])
    for n, g in enumerate(goals):
        tv = g.get("target_value")
        v |= {f"goal{n}_type": g.get("type") or "", f"goal{n}_measure": g.get("measure") or "",
              f"goal{n}_target": g.get("target", ""), f"goal{n}_target_value": "" if tv is None else str(tv),
              f"goal{n}_by": g.get("by") or "", f"goal{n}_text": g.get("text", "")}  # fmt: skip
    v["_counts"] = {"bikes": len(bikes), "injuries": len(inj.get("injuries", [])), "others": len(others),
                    "goals": len(goals)}  # fmt: skip
    return v | {k: settings.get(k) or "" for k in ("input_level", "detail", "encouragement")}


def _page(request: Request, me: dict, first: bool, errors: list[str] | None = None, values: dict | None = None):
    current = athletes.coach_profile(me["id"])
    v = values if values is not None else flat((current or {}).get("sections") or {}, athletes.coach_settings(me["id"]))
    counts = v.get("_counts") or {}
    ctx = {"first": first, "errors": errors or [], "days": DAYS, "choices": CHOICES, "measures": MEASURES,
           "options": athletes.COACH_SETTINGS, "v": v, "help": HELP, "bikes": range(counts.get("bikes", 0) + 1),
           "injuries": range(counts.get("injuries", 0) + 1), "others": range(counts.get("others", 0) + 1),
           "goals": range(counts.get("goals", 0) + 1)}  # fmt: skip
    if first:
        return render(request, "profile.html", me=me, **ctx)
    return _sections.page(request, me, "profile", **ctx)


@router.get("/setup/profile")
def first_profile(request: Request):
    return _page(request, need_user(request), first=True)


@router.get("/settings/profile")
def profile_page(request: Request):
    return _page(request, need_user(request), first=False)


@router.get("/setup/chat")
def old_chat(request: Request):
    return go("/setup/profile")


@router.post("/settings/profile")
async def save(request: Request):
    me = need_user(request)
    form = {k: v for k, v in (await request.form()).items() if k != "csrf_token"}
    try:
        changes = sections(form)
        athletes.save_coach_profile(me["id"], changes, "onboarding" if form.get("first") else "settings",
                                    confirmed=True)  # fmt: skip
        mix = changes["training_preferences"]["intensity_mix"]
        if mix:
            athletes.save_profile(me["id"], intensity_mix=mix)
    except ValueError as exc:
        return _page(request, me, bool(form.get("first")), [str(exc)])
    flash(request, "Saved. The coach reads this with every ride.")
    return go("/" if form.get("first") else "/settings/profile")
