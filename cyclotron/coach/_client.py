"""Calling Anthropic for the coach (D3 section 7.3; v1 coach_api.py). The only file that imports anthropic.

One key for all athletes, entered by the admin and stored encrypted by `settings`. No spending cap in the app:
when Anthropic refuses for credit, the key or a spend limit, the coach pauses with a plain message and the reason
is kept for every page until the next good call (v1).
"""

import time

import anthropic
import pydantic

from cyclotron.platform import api as platform
from cyclotron.settings import api as settings

DEFAULT_MODEL = "claude-opus-5-5"  # JP, 10 Dec; admin can switch. v1 used claude-sonnet-5-5
# v1 coach_api.EFFORTS, plus reply, chat and weekly (D3 7.3 Choice). Set explicitly: Opus 5.5 defaults to medium.
EFFORTS = {"check": "medium", "note": "high", "flag": "medium", "onboarding": "medium", "key_test": "low",
           "reply": "high", "chat": "medium", "weekly": "high", "plan": "high"}  # fmt: skip
REPLY_TOKENS = 3000  # v1 coach_notes: the note itself
PLAN_REPLY_TOKENS = 6000  # M3: plan-capable calls get a bigger reply allowance (costs nothing unless used)
THINKING_TOKENS = 12000  # v1 coach_api: room for thinking on top
MAX_TOKENS = REPLY_TOKENS + THINKING_TOKENS
PLAN_CAPABLE_KINDS = ("plan", "chat", "note", "reply", "check")
MAX_OPTIONAL = 24  # v1 coach_api: structured outputs take at most 24 optional properties per request
MAX_UNIONS = 16  # v1 coach_api: and at most 16 union properties
MAX_RETRIES = 2  # v1 coach_api.MAX_RETRIES; the SDK retries 429, 5xx and lost connections itself
TIMEOUT = anthropic.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)  # v1 coach_api.TIMEOUT
FALLBACK_BETA = "server-side-fallback-2026-07-01"
SPEND_LIMIT_PREFIX = "you have reached your specified api usage limits"  # v1
SPEND_CAP_CODE = "enforced_spend_limit_reached"  # v1


class CoachPaused(Exception):
    """The coach can't run right now. The message is plain English for the athlete."""


class BadReply(Exception):
    """The reply was cut short, declined or not in the right shape. Nothing is saved."""

    def __init__(self, message: str, *, stop_reason: str | None = None, call_id: int | None = None) -> None:
        super().__init__(message)
        self.stop_reason = stop_reason
        self.call_id = call_id


def plan_capable(kind: str) -> bool:
    """True for call kinds that may carry a plan card when enabled by the caller."""
    return kind in PLAN_CAPABLE_KINDS


def model() -> str:
    return settings.get("coach_model") or DEFAULT_MODEL


def effort(kind: str) -> str:
    if kind not in EFFORTS:
        raise ValueError(f"Unknown kind of coach call: {kind}")
    return settings.get(f"coach_effort_{kind}") or EFFORTS[kind]


def paused_reason() -> str | None:
    return settings.get("coach_paused") or None


def _message(exc: anthropic.APIStatusError) -> tuple[str, str]:
    body = exc.body if isinstance(exc.body, dict) else {}
    error = body.get("error", body) if isinstance(body.get("error", body), dict) else {}
    details = error.get("details") if isinstance(error.get("details"), dict) else {}
    return str(error.get("message") or exc.message or "").lower(), str(details.get("error_code") or "")


def classify(exc: Exception) -> tuple[str, bool]:
    """Plain-English reason for a failed call and whether it pauses the coach (v1 coach_api.classify)."""
    if isinstance(exc, anthropic.APIConnectionError):
        return "Couldn't reach Anthropic. Check the server's internet connection and try again.", False
    if not isinstance(exc, anthropic.APIStatusError):
        return f"The coach call failed ({type(exc).__name__}). See the event log.", False
    status = exc.status_code
    message, code = _message(exc)
    if status == 402 or "credit balance" in message:
        return ("Coaching has paused: the Anthropic credit has run out. Top up on the Claude Console and it "
                "carries on."), True  # fmt: skip
    if status in (401, 403):
        return "Coaching has paused: the Anthropic key isn't accepted. The admin can add a new one in Settings.", True
    if status == 400 and message.startswith(SPEND_LIMIT_PREFIX):
        return ("Coaching has paused: the spend limit set on the Claude Console has been reached. Raise it there "
                "and coaching carries on."), True  # fmt: skip
    if status == 429 and code == SPEND_CAP_CODE:
        return ("Coaching has paused: the Anthropic account has reached its monthly spend cap. Coaching resumes "
                "at the start of next month, or sooner if the cap is raised on the Claude Console."), True  # fmt: skip
    if status == 429:
        return "The coach is busy (rate limit). Try again in a few minutes.", False
    if status >= 500:
        return "Anthropic's service didn't answer properly. Try again in a few minutes.", False
    return f"The coach call failed (HTTP {status}). See the event log.", False


def client(key: str) -> anthropic.Anthropic:
    """Kept separate so tests can give a fake client."""
    return anthropic.Anthropic(api_key=key, max_retries=MAX_RETRIES, timeout=TIMEOUT)


def _record(athlete_id: int, kind: str, used_model: str, level: str, started: str, t0: float, **fields) -> int:
    columns = {"athlete_id": athlete_id, "kind": kind, "model": used_model, "effort": level, "started_utc": started,
               "duration_ms": int((time.monotonic() - t0) * 1000), **fields}  # fmt: skip
    with platform.connect() as conn:
        cur = conn.execute(
            f"INSERT INTO coach_calls ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})",
            tuple(columns.values()),
        )
        return cur.lastrowid


def call(
    athlete_id: int,
    kind: str,
    system: list[dict],
    content: list[dict],
    shape: type[pydantic.BaseModel],
    reply_tokens: int = REPLY_TOKENS,
):
    """One streamed call whose reply must match `shape`. Returns (parsed reply, call id).
    Raises CoachPaused when the coach can't run, BadReply when the reply can't be used."""
    key = settings.anthropic_key()
    if not key:
        raise CoachPaused("The coach isn't set up yet: the admin needs to add an Anthropic key in Settings.")
    used_model, level, started, t0 = model(), effort(kind), platform.utc_now(), time.monotonic()
    try:
        with client(key).beta.messages.stream(
            model=used_model,
            max_tokens=reply_tokens + THINKING_TOKENS,
            thinking={"type": "adaptive"},
            output_config={"effort": level},
            output_format=shape,
            system=system,
            messages=[{"role": "user", "content": content}],
            betas=[FALLBACK_BETA],
            fallbacks="default",
        ) as stream:
            reply = stream.get_final_message()
    except (anthropic.APIError, pydantic.ValidationError, ValueError) as exc:
        if isinstance(exc, pydantic.ValidationError | ValueError):
            call_id = _record(athlete_id, kind, used_model, level, started, t0, error=f"shape: {exc}"[:1000])
            raise BadReply(str(exc), call_id=call_id) from None
        reason, pause = classify(exc)
        _record(athlete_id, kind, used_model, level, started, t0, error=f"{type(exc).__name__}: {exc}"[:1000])
        platform.log(athlete_id, "coach", "error" if pause else "warning", reason, "coach")
        if pause:
            settings.set("coach_paused", reason)
        raise CoachPaused(reason) from exc
    usage = reply.usage
    call_id = _record(
        athlete_id, kind, used_model, level, started, t0, stop_reason=reply.stop_reason,
        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
        cache_read_tokens=usage.cache_read_input_tokens, cache_write_tokens=usage.cache_creation_input_tokens,
    )  # fmt: skip
    if paused_reason():
        settings.set("coach_paused", None)
        platform.log(athlete_id, "coach", "ok", "Coach running again", "coach")
    if reply.stop_reason in ("refusal", "max_tokens") or reply.parsed_output is None:
        platform.log(athlete_id, "coach", "warning", f"Coach reply unusable: stop reason {reply.stop_reason}", "coach")
        raise BadReply(f"stop reason {reply.stop_reason}", stop_reason=reply.stop_reason, call_id=call_id)
    return reply.parsed_output, call_id


def test_key(key: str) -> tuple[bool, str]:
    """A tiny call that checks a key and that there is credit (v1 test_key)."""
    try:
        client(key).messages.create(
            model=model(), max_tokens=64, output_config={"effort": effort("key_test")},
            messages=[{"role": "user", "content": "Reply with OK."}],
        )  # fmt: skip
    except anthropic.APIError as exc:
        return False, classify(exc)[0]
    return True, "The key works and the account has credit."
