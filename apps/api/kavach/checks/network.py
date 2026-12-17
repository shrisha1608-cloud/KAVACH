"""SSRF-guarded live network adapters for URL unshortening, RDAP domain age, and Safe Browsing."""

from __future__ import annotations

import ipaddress
import os
import re
import socket
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from kavach.config import ENVIRONMENT

SAFE_BROWSING_API_KEY = os.getenv("KAVACH_SAFE_BROWSING_API_KEY", "").strip()


def is_live_network_checks_enabled() -> bool:
    """Return True by default in production (unless explicitly disabled via KAVACH_LIVE_NETWORK_CHECKS=false)."""
    raw = os.getenv("KAVACH_LIVE_NETWORK_CHECKS")
    if raw is not None and raw.strip() != "":
        return raw.strip().lower() in {"1", "true", "yes"}
    env = os.getenv("KAVACH_ENV", ENVIRONMENT).strip().lower()
    return env == "production"


LIVE_NETWORK_CHECKS_ENABLED = is_live_network_checks_enabled()

_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")

ResolveFn = Callable[[str, int | None], list[Any]]


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    # Unwrap IPv4-mapped IPv6 (e.g. ::ffff:127.0.0.1 or ::ffff:169.254.169.254)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def resolve_safe_public_ip(url: str, *, resolve_fn: ResolveFn | None = None) -> tuple[str, str, int, str, str] | None:
    """Resolve DNS ONCE, verify ALL IPs are public, and return (scheme, pinned_ip, port, path_query, orig_host).

    Pinning the resolved IP prevents TOCTOU DNS-rebinding attacks between validation and connection.
    """
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        return None
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        return None
    port = parsed.port or (443 if scheme == "https" else 80)
    path_query = parsed.path or "/"
    if parsed.query:
        path_query = f"{path_query}?{parsed.query}"

    # IP literal check
    try:
        ipaddress.ip_address(host)
        if not _is_public_ip(host):
            return None
        return (scheme, host, port, path_query, host)
    except ValueError:
        pass

    resolver = resolve_fn or socket.getaddrinfo
    try:
        infos = resolver(host, port)
    except OSError:
        return None
    if not infos:
        return None
    pinned_ip: str | None = None
    for info in infos:
        sockaddr = info[4]
        ip_str = str(sockaddr[0])
        if not _is_public_ip(ip_str):
            return None
        if pinned_ip is None:
            pinned_ip = ip_str
    if pinned_ip is None:
        return None
    return (scheme, pinned_ip, port, path_query, host)


def is_safe_public_url(url: str, *, resolve_fn: ResolveFn | None = None) -> bool:
    """Reject non-HTTP(S) schemes and any host resolving to private, loopback, link-local, or metadata IPs."""
    return resolve_safe_public_ip(url, resolve_fn=resolve_fn) is not None


def unshorten_url_http(url: str, *, timeout: float = 3.0, resolve_fn: ResolveFn | None = None) -> str | None:
    """Perform a single-hop SSRF-guarded HEAD request pinned to the verified public IP (anti-DNS-rebinding)."""
    pinned = resolve_safe_public_ip(url, resolve_fn=resolve_fn)
    if pinned is None:
        return None
    scheme, pinned_ip, port, path_query, orig_host = pinned
    ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
    default_port = (scheme == "https" and port == 443) or (scheme == "http" and port == 80)
    netloc = ip_host if default_port else f"{ip_host}:{port}"
    target_req_url = f"{scheme}://{netloc}{path_query}"
    req_headers = {"Host": orig_host}
    kwargs: dict[str, Any] = {"follow_redirects": False, "timeout": timeout, "headers": req_headers}
    if scheme == "https":
        kwargs["extensions"] = {"sni_hostname": orig_host.encode("ascii")}

    try:
        resp = httpx.head(target_req_url, **kwargs)
    except (httpx.HTTPError, OSError):
        return None
    if resp.status_code in {301, 302, 303, 307, 308}:
        location = resp.headers.get("Location") or resp.headers.get("location")
        if not location:
            return None
        target = urljoin(url, str(location).strip())
        if resolve_safe_public_ip(target, resolve_fn=resolve_fn) is None:
            return None
        return str(target)
    return None


def lookup_domain_age_rdap(domain: str, *, timeout: float = 3.0) -> int | None:
    """Query public RDAP for domain registration date and return age in days (None on failure)."""
    cleaned = domain.strip().lower().rstrip(".")
    if not _DOMAIN_RE.match(cleaned):
        return None
    try:
        resp = httpx.get(f"https://rdap.org/domain/{cleaned}", follow_redirects=True, timeout=timeout)
    except (httpx.HTTPError, OSError):
        return None
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
    except ValueError:
        return None
    for ev in data.get("events") or []:
        if str(ev.get("eventAction", "")).lower() in {"registration", "registered"}:
            raw_date = str(ev.get("eventDate", "")).strip()
            if raw_date:
                try:
                    dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    delta = datetime.now(timezone.utc) - dt
                    return max(0, delta.days)
                except ValueError:
                    return None
    return None


def lookup_safe_browsing(
    url: str,
    *,
    api_key: str | None = None,
    timeout: float = 3.0,
) -> bool | None:
    """Query Google Safe Browsing v4 threatMatches:find (returns None when API key is unset or on error)."""
    key = SAFE_BROWSING_API_KEY if api_key is None else api_key.strip()
    if not key:
        return None
    if not is_safe_public_url(url):
        return None
    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={key}"
    payload = {
        "client": {"clientId": "kavach", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        resp = httpx.post(endpoint, json=payload, timeout=timeout)
    except (httpx.HTTPError, OSError):
        return None
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
    except ValueError:
        return None
    matches = data.get("matches")
    return bool(matches)
