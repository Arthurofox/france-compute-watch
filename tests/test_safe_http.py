"""Offline tests for bounded HTTP evidence collection."""

from __future__ import annotations

from io import BytesIO
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from france_compute_watch.safe_http import (
    MAX_RETRY_DELAY_SECONDS,
    SafeHttpError,
    _AllowlistedRedirectHandler,
    request_bytes,
)


class _FakeHttpResponse:
    def __init__(self, content: bytes, *, final_url: str, content_length: int | None = None):
        self._stream = BytesIO(content)
        self._final_url = final_url
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def geturl(self) -> str:
        return self._final_url

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def _request(*, max_bytes: int = 8) -> bytes:
    return request_bytes(
        "https://evidence.example/api",
        allowed_hosts={"evidence.example"},
        accept="application/json",
        user_agent="FranceComputeWatch/test",
        timeout=5,
        max_bytes=max_bytes,
    )


def test_request_bytes_rejects_oversized_content_length(monkeypatch) -> None:
    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"oversized",
            final_url="https://evidence.example/api",
            content_length=9,
        ),
    )

    with pytest.raises(SafeHttpError, match="exceeds the 8 byte limit"):
        _request()


def test_request_bytes_bounds_streams_without_content_length(monkeypatch) -> None:
    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"oversized",
            final_url="https://evidence.example/api",
        ),
    )

    with pytest.raises(SafeHttpError, match="exceeds the 8 byte limit"):
        _request()


def test_request_bytes_rejects_unapproved_initial_hosts_and_redirects(monkeypatch) -> None:
    with pytest.raises(SafeHttpError, match="Unapproved HTTP host"):
        request_bytes(
            "https://untrusted.example/api",
            allowed_hosts={"evidence.example"},
            accept="application/json",
            user_agent="FranceComputeWatch/test",
            timeout=5,
            max_bytes=8,
        )

    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"{}",
            final_url="https://untrusted.example/redirect",
        ),
    )
    with pytest.raises(SafeHttpError, match="Unsafe HTTP redirect"):
        _request()


def test_redirect_handler_rejects_an_unapproved_location_before_following() -> None:
    handler = _AllowlistedRedirectHandler(frozenset({"evidence.example"}))

    with pytest.raises(SafeHttpError, match="Unsafe HTTP redirect"):
        handler.redirect_request(
            Request("https://evidence.example/api"),
            None,
            302,
            "Found",
            {},
            "https://untrusted.example/redirect",
        )


def test_retry_after_delay_has_a_hard_cap(monkeypatch) -> None:
    delays: list[float] = []
    attempts = 0

    def open_request(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise HTTPError(
                "https://evidence.example/api",
                429,
                "rate limited",
                {"Retry-After": "999999"},
                None,
            )
        return _FakeHttpResponse(b"{}", final_url="https://evidence.example/api")

    monkeypatch.setattr("france_compute_watch.safe_http._open_request", open_request)
    monkeypatch.setattr("france_compute_watch.safe_http.sleep", delays.append)

    assert (
        request_bytes(
            "https://evidence.example/api",
            allowed_hosts={"evidence.example"},
            accept="application/json",
            user_agent="FranceComputeWatch/test",
            timeout=5,
            max_bytes=8,
            attempts=2,
        )
        == b"{}"
    )
    assert delays == [MAX_RETRY_DELAY_SECONDS]


def test_request_bytes_adds_scoped_headers_without_allowing_transport_overrides(
    monkeypatch,
) -> None:
    observed_headers: dict[str, str] = {}

    def open_request(request, **_kwargs):
        observed_headers.update(dict(request.header_items()))
        return _FakeHttpResponse(b"{}", final_url="https://evidence.example/api")

    monkeypatch.setattr("france_compute_watch.safe_http._open_request", open_request)

    result = request_bytes(
        "https://evidence.example/api",
        allowed_hosts={"evidence.example"},
        accept="application/json",
        user_agent="FranceComputeWatch/test",
        timeout=5,
        max_bytes=8,
        headers={"Authorization": "Bearer fictional-test-key"},
    )

    assert result == b"{}"
    assert observed_headers["Authorization"] == "Bearer fictional-test-key"
    with pytest.raises(SafeHttpError, match="reserved HTTP header"):
        request_bytes(
            "https://evidence.example/api",
            allowed_hosts={"evidence.example"},
            accept="application/json",
            user_agent="FranceComputeWatch/test",
            timeout=5,
            max_bytes=8,
            headers={"Host": "untrusted.example"},
        )

    with pytest.raises(SafeHttpError, match="Invalid or reserved HTTP header"):
        request_bytes(
            "https://evidence.example/api",
            allowed_hosts={"evidence.example"},
            accept="application/json",
            user_agent="FranceComputeWatch/test",
            timeout=5,
            max_bytes=8,
            headers={object(): "value"},  # type: ignore[dict-item]
        )
