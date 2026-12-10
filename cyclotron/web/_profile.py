"""The coach profile as a plain form (JP, 10 Dec: the setup questions are determinate, so no coach call): at first
login after the setup form, and later in Settings as What the coach knows. No tokens are spent here."""

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.science import api as science
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
BIKES, INJURIES = 2, 2  # rows on the form; more go in notes
CHOICES = {
    "company": ("solo", "group", "mixed"),
    "style": ("structured", "unstructured", "mixed"),
    "intensity_mix": science.MIXES,
    "goal_type": ("general", "event", "metric"),
}
MEASURES = {"watts_at_z2": "Watts at the middle of Power Z2", "ftp": "FTP", "best_5min": "Best 5-minute power",
            "best_20min": "Best 20-minute power", "weight": "Weight", "other": "Other"}  # athletes MEASURES  # fmt: skip


def sections(form: dict) -> dict:
    """The form's answers as coach profile sections, in the shapes athletes checks."""
    f = {k: str(v).strip() for k, v in form.items()}
    bikes = [{"name": f[f"bike{n}"], "fit": f.get(f"bike{n}_fit", "")}
             for n in range(BIKES) if f.get(f"bike{n}")]  # fmt: skip
    injuries = [{"area": f[f"injury{n}"], "status": f.get(f"injury{n}_status") or "current",
                 "notes": f.get(f"injury{n}_notes", "")} for n in range(INJURIES) if f.get(f"injury{n}")]  # fmt: skip
    goal = {"type": f.get("goal_type") or "general", "measure": f.get("goal_measure") or None,
            "target": f.get("goal_target", ""), "by": f.get("goal_by") or None, "text": f.get("goal_text", "")}  # fmt: skip
    if goal["type"] != "metric":
        goal["measure"] = None
    out = {
        "background": f.get("background", ""),
        "current_training": {"company": f.get("company") or None, "notes": f.get("current_notes", "")},
        "availability": {"days": [d for d in DAYS if f.get(f"day_{d}") == "1"], "long_day": f.get("long_day") or None},
        "indoor_setup": {"trainer": f.get("trainer", ""), "power_source": f.get("power_source", ""),
                         "erg": {"yes": True, "no": False}.get(f.get("erg", ""))},
        "kit": {"bikes": bikes},
        "injuries": {"injuries": injuries, "none": f.get("no_injuries") == "1" and not injuries,
                     "notes": f.get("injury_notes", "")},
        "training_preferences": {"style": f.get("style") or None, "intensity_mix": f.get("intensity_mix") or None,
                                 "notes": f.get("preference_notes", "")},
        "other_activities": {"activities": [{"name": line[:60]} for line in f.get("other", "").splitlines()
                                            if line.strip()]},
        "goals": {"goals": [goal] if goal["text"] or goal["target"] or goal["measure"] else []},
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
    for n, b in enumerate((p.get("kit") or {}).get("bikes", [])[:BIKES]):
        v |= {f"bike{n}": b["name"], f"bike{n}_fit": b.get("fit", "")}
    inj = p.get("injuries") or {}
    for n, i in enumerate(inj.get("injuries", [])[:INJURIES]):
        v |= {f"injury{n}": i["area"], f"injury{n}_status": i["status"], f"injury{n}_notes": i.get("notes", "")}
    v |= {"no_injuries": "1" if inj.get("none") else "", "injury_notes": inj.get("notes", "")}
    v["other"] = "\n".join(a["name"] for a in (p.get("other_activities") or {}).get("activities", []))
    goal = ((p.get("goals") or {}).get("goals") or [{}])[0]
    v |= {
        "goal_type": goal.get("type") or "",
        "goal_measure": goal.get("measure") or "",
        "goal_target": goal.get("target", ""),
        "goal_by": goal.get("by") or "",
        "goal_text": goal.get("text", ""),
    }
    return v | {k: settings.get(k) or "" for k in ("input_level", "detail", "encouragement")}


def _page(request: Request, me: dict, first: bool, errors: list[str] | None = None, values: dict | None = None):
    current = athletes.coach_profile(me["id"])
    v = values if values is not None else flat((current or {}).get("sections") or {}, athletes.coach_settings(me["id"]))
    return render(request, "profile.html", me=me, first=first, errors=errors or [], days=DAYS, choices=CHOICES,
                  measures=MEASURES, options=athletes.COACH_SETTINGS, v=v, bikes=range(BIKES),
                  injuries=range(INJURIES))  # fmt: skip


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
    return go("/" if form.get("first") else "/settings")
