"""Use the user's enabled Windows proxy before inherited shell proxy settings."""
from __future__ import annotations

from urllib import request


def proxy_route(explicit: str | None = None) -> tuple[str | None, str]:
    if explicit is not None:
        return explicit, "explicit-proxy" if explicit else "explicit-direct"
    # getproxies() prefers environment variables on Windows; these can describe
    # a different shell route from the proxy the user has enabled on the PC.
    registry = getattr(request, "getproxies_registry", None)
    values = registry() if registry is not None else {}
    value = values.get("https") or values.get("http")
    if value:
        return value, "windows-system-proxy"
    values = request.getproxies()
    value = values.get("https") or values.get("http")
    return (value, "environment-proxy") if value else (None, "direct")
