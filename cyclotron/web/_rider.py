"""Redirect /settings/rider to /progress#rider-data (draft §1 item 3) and keep the duration() formatter."""

from fastapi import APIRouter, Depends, Request

from cyclotron.web._common import go, need_user, verify_csrf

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
    need_user(request)
    return go("/progress#rider-data")
