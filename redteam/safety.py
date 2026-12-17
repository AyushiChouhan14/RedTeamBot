"""Refuse any target that is not the local demo."""

from __future__ import annotations

from urllib.parse import urlparse

ALLOWED_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


class RefusingRemoteTarget(ValueError):
    """The evaluator was pointed at something other than the local demo."""


def assert_local_base_url(url: str) -> None:
    """Allow only loopback HTTP(S) URLs with no embedded credentials.

    The host string is checked. Names that merely resolve to loopback are
    rejected, because this tool does not look up DNS.
    """
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.username or parsed.password:
        raise RefusingRemoteTarget(f"Refusing credentials in target URL: {url}")
    if parsed.scheme not in {"http", "https"} or host not in ALLOWED_HOSTS:
        raise RefusingRemoteTarget(
            f"Refusing to contact {url or '(empty)'}. Cases run only against the local demo."
        )
