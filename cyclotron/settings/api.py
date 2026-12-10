"""settings: shared admin settings. The Anthropic key is kept encrypted (D3 section 4)."""

from cyclotron.settings._values import get, set  # noqa: A004

__all__ = ["anthropic_key", "get", "set"]


def anthropic_key() -> str | None:
    return get("anthropic_key")
