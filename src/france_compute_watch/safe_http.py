"""Bounded HTTPS reads for allowlisted evidence services."""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

TRANSIENT_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})
READ_CHUNK_BYTES = 64 * 1024
MAX_RETRY_DELAY_SECONDS = 30
RESERVED_REQUEST_HEADERS = frozenset(
    {"accept", "content-length", "content-type", "host", "user-agent"}
)
HTTP_HEADER_NAME_PATTERN = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$")


class SafeHttpError(RuntimeError):
    """Raised when an HTTP evidence read fails its safety boundary."""


@dataclass(frozen=True)
class SafeHttpResponse:
    """One bounded response and its allowlisted final URL."""

    content: bytes
    final_url: str


def _validated_host(url: str, allowed_hosts: frozenset[str], *, redirect: bool) -> str:
    try:
        parsed = urlsplit(url)
    except (TypeError, ValueError) as error:
        raise SafeHttpError(f"Invalid HTTP URL: {url!r}") from error
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not hostname or parsed.username or parsed.password:
        label = "redirect" if redirect else "URL"
        raise SafeHttpError(f"Unsafe HTTP {label}: {url}")
    if hostname not in allowed_hosts:
        label = "Unsafe HTTP redirect" if redirect else "Unapproved HTTP host"
        raise SafeHttpError(f"{label}: {hostname}")
    return hostname


def _read_bounded(response, *, url: str, max_bytes: int) -> bytes:
    content_length = response.headers.get("Content-Length")
    if content_length is not None:
        try:
            declared_bytes = int(content_length)
        except (TypeError, ValueError) as error:
            raise SafeHttpError(f"Invalid Content-Length from {url}: {content_length!r}") from error
        if declared_bytes < 0:
            raise SafeHttpError(f"Invalid Content-Length from {url}: {content_length!r}")
        if declared_bytes > max_bytes:
            raise SafeHttpError(f"Response from {url} exceeds the {max_bytes} byte limit")

    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = response.read(min(READ_CHUNK_BYTES, max_bytes + 1 - total))
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)
        total += len(chunk)
        if total > max_bytes:
            raise SafeHttpError(f"Response from {url} exceeds the {max_bytes} byte limit")


class _AllowlistedRedirectHandler(HTTPRedirectHandler):
    """Validate every redirect destination before urllib follows it."""

    def __init__(self, allowed_hosts: frozenset[str]):
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validated_host(newurl, self.allowed_hosts, redirect=True)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_request(request: Request, *, timeout: int, allowed_hosts: frozenset[str]):
    opener = build_opener(_AllowlistedRedirectHandler(allowed_hosts))
    return opener.open(request, timeout=timeout)


def request_http(
    url: str,
    *,
    allowed_hosts: Collection[str],
    accept: str,
    user_agent: str,
    timeout: int,
    max_bytes: int,
    attempts: int = 1,
    data: bytes | None = None,
    content_type: str | None = None,
    headers: Mapping[str, str] | None = None,
) -> SafeHttpResponse:
    """Read one allowlisted HTTPS response with retries and a hard byte limit."""
    normalized_hosts = frozenset(host.lower() for host in allowed_hosts)
    if max_bytes < 1:
        raise SafeHttpError("HTTP response limit must be at least one byte")
    if attempts < 1:
        raise SafeHttpError("HTTP attempts must be at least one")
    _validated_host(url, normalized_hosts, redirect=False)
    request_headers = {"Accept": accept, "User-Agent": user_agent}
    for name, value in (headers or {}).items():
        if (
            not isinstance(name, str)
            or not HTTP_HEADER_NAME_PATTERN.fullmatch(name)
            or name.casefold() in RESERVED_REQUEST_HEADERS
        ):
            raise SafeHttpError(f"Invalid or reserved HTTP header: {name!r}")
        if not isinstance(value, str) or "\r" in value or "\n" in value:
            raise SafeHttpError(f"Invalid value for HTTP header: {name!r}")
        request_headers[name] = value
    if data is not None and content_type is not None:
        request_headers["Content-Type"] = content_type
    request = Request(
        url,
        data=data,
        headers=request_headers,
        method="POST" if data is not None else "GET",
    )
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        try:
            with _open_request(
                request,
                timeout=timeout,
                allowed_hosts=normalized_hosts,
            ) as response:
                final_url = response.geturl()
                _validated_host(final_url, normalized_hosts, redirect=True)
                return SafeHttpResponse(
                    content=_read_bounded(response, url=url, max_bytes=max_bytes),
                    final_url=final_url,
                )
        except SafeHttpError:
            raise
        except HTTPError as error:
            last_error = error
            if error.code not in TRANSIENT_HTTP_STATUSES or attempt == attempts:
                break
            retry_after = error.headers.get("Retry-After")
            requested_delay = (
                float(retry_after) if retry_after and retry_after.isdigit() else 2 ** (attempt - 1)
            )
            sleep(min(requested_delay, MAX_RETRY_DELAY_SECONDS))
        except (URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt == attempts:
                break
            sleep(min(2 ** (attempt - 1), MAX_RETRY_DELAY_SECONDS))

    raise SafeHttpError(f"HTTP request failed for {url}: {last_error}") from last_error


def request_bytes(
    url: str,
    *,
    allowed_hosts: Collection[str],
    accept: str,
    user_agent: str,
    timeout: int,
    max_bytes: int,
    attempts: int = 1,
    data: bytes | None = None,
    content_type: str | None = None,
    headers: Mapping[str, str] | None = None,
) -> bytes:
    """Read one allowlisted HTTPS response with retries and a hard byte limit."""
    return request_http(
        url,
        allowed_hosts=allowed_hosts,
        accept=accept,
        user_agent=user_agent,
        timeout=timeout,
        max_bytes=max_bytes,
        attempts=attempts,
        data=data,
        content_type=content_type,
        headers=headers,
    ).content
