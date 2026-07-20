"""Tests for OpenCARWINGS API client retry behavior."""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
import pytest
from yarl import URL

from custom_components.opencarwings.api_client import OpenCarwingsApiClient


class DnsTimeoutClientError(aiohttp.ClientError):
    """Client error matching DNS timeout retry pattern."""


class GenericClientError(aiohttp.ClientError):
    """Non-retryable generic client error."""


class FakeResponse:
    """Simple async response context manager."""

    def __init__(self, payload: Any = None, error: Exception | None = None) -> None:
        self._payload = payload
        self._error = error

    async def __aenter__(self) -> "FakeResponse":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    def raise_for_status(self) -> None:
        if self._error:
            raise self._error

    async def json(self) -> Any:
        return self._payload


class FakeSession:
    """Minimal fake aiohttp session for deterministic tests."""

    def __init__(self, responses: list[FakeResponse], *, closed: bool = False) -> None:
        self._responses = responses
        self.request_calls: list[tuple[str, str, dict[str, Any]]] = []
        self.closed = closed
        self.close_called = False

    def request(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        self.request_calls.append((method, url, kwargs))
        if not self._responses:
            raise AssertionError("No more fake responses available")
        return self._responses.pop(0)

    async def close(self) -> None:
        self.close_called = True
        self.closed = True


@pytest.mark.asyncio
async def test_get_car_data_retries_once_on_dns_timeout_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DNS timeout should retry once with jitter, then succeed."""
    monkeypatch.setattr("random.random", lambda: 0.0)
    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    session = FakeSession(
        [
            FakeResponse(
                error=DnsTimeoutClientError(
                    "Timeout while contacting DNS servers"
                )
            ),
            FakeResponse(payload=[{"vin": "VIN123"}]),
        ]
    )
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    data = await client.async_get_car_data()

    assert "VIN123" in data
    assert len(session.request_calls) == 2
    assert sleep_calls == [2.0]


@pytest.mark.asyncio
async def test_get_car_data_stops_after_three_dns_timeouts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DNS timeout retries should stop after the third failure."""
    monkeypatch.setattr("random.random", lambda: 0.0)
    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    session = FakeSession(
        [
            FakeResponse(
                error=DnsTimeoutClientError(
                    "Timeout while contacting DNS servers"
                )
            ),
            FakeResponse(
                error=DnsTimeoutClientError(
                    "Timeout while contacting DNS servers"
                )
            ),
            FakeResponse(
                error=DnsTimeoutClientError(
                    "Timeout while contacting DNS servers"
                )
            ),
        ]
    )
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    with pytest.raises(DnsTimeoutClientError):
        await client.async_get_car_data()

    assert len(session.request_calls) == 3
    assert sleep_calls == [2.0, 4.0]


@pytest.mark.asyncio
async def test_non_dns_client_error_does_not_retry() -> None:
    """Non-DNS client errors should not be retried."""
    session = FakeSession([FakeResponse(error=GenericClientError("connection reset"))])
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    with pytest.raises(GenericClientError):
        await client.async_get_car_data()

    assert len(session.request_calls) == 1


@pytest.mark.asyncio
async def test_http_status_error_does_not_retry() -> None:
    """HTTP status errors should be propagated without retry."""
    request_info = aiohttp.RequestInfo(
        url=URL("https://example.com/api/car/"),
        method="GET",
        headers={},
        real_url=URL("https://example.com/api/car/"),
    )
    status_error = aiohttp.ClientResponseError(
        request_info=request_info,
        history=(),
        status=500,
        message="server error",
        headers=None,
    )
    session = FakeSession([FakeResponse(error=status_error)])
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    with pytest.raises(aiohttp.ClientResponseError):
        await client.async_get_car_data()

    assert len(session.request_calls) == 1


@pytest.mark.asyncio
async def test_send_command_uses_same_dns_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST command path should share DNS timeout retry behavior."""
    monkeypatch.setattr("random.random", lambda: 0.0)

    async def fake_sleep(delay: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    session = FakeSession(
        [
            FakeResponse(
                error=DnsTimeoutClientError(
                    "Timeout while contacting DNS servers"
                )
            ),
            FakeResponse(payload={"status": "success"}),
        ]
    )
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    success = await client.async_send_command("VIN123", 1, {"command": "refresh"})

    assert success is True
    assert len(session.request_calls) == 2
    method, _, _ = session.request_calls[0]
    assert method == "POST"


@pytest.mark.asyncio
async def test_async_close_does_not_close_shared_session() -> None:
    """A provided shared session should not be closed by the client."""
    session = FakeSession([FakeResponse(payload=[])])
    client = OpenCarwingsApiClient("token", "https://example.com", session=session)

    await client.async_close()

    assert session.close_called is False
