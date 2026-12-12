"""What the coach knows > What your rides show (D4 Settings): the data profile the coach reads, read-only, as
v1's card showed it (v1 _card_coach_data.html). Display only: dataprofile works it out after every sync."""

from datetime import datetime

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.dataprofile import api as dataprofile
from cyclotron.web import _sections
from cyclotron.web._common import need_user, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])


def duration(seconds: int) -> str:
    """5 s, 1 min, 1 h 30 for the records table."""
    if seconds < 60:
        return f"{seconds} s"
    if seconds < 3600:
        return f"{seconds // 60} min" + (f" {seconds % 60} s" if seconds % 60 else "")
    return f"{seconds // 3600} h" + (f" {seconds % 3600 // 60:02d}" if seconds % 3600 else "")


@router.get("/settings/rider")
def rider_page(request: Request):
    me = need_user(request)
    today = datetime.now(athletes.zone(me["id"])).date()
    return _sections.page(request, me, "rider", dp=dataprofile.get(me["id"], today) or dataprofile.refresh(me["id"]),
                  dur=duration)  # fmt: skip
