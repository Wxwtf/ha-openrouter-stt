"""Tests for the OpenRouter API client."""

from __future__ import annotations

import asyncio
import base64
import json
from functools import wraps

import pytest

from custom_components.openrouter_stt.api import (
    OpenRouterAuthError,
    OpenRouterSTTClient,
    OpenRouterSTTError,
    OpenRouterTimeoutError,
)
from custom_components.openrouter_stt.const import DEFAULT_MODEL


def run_async(function):
    """Run an async test without requiring a pytest async plugin."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        return asyncio.run(function(*args, **kwargs))

    return wrapper


class MockResponse:
    def __init__(
        self, status: int = 200, body: dict | None = None, headers: dict | None = None
    ) -> None:
        self.status = status
        self.body = body or {}
        self.headers = headers or {}

    async def __aenter__(self) -> MockResponse:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def json(self, **kwargs: object) -> dict:
        return self.body

    async def text(self) -> str:
        return json.dumps(self.body)


class MockSession:
    def __init__(self, response: MockResponse | None = None) -> None:
        self.response = response or MockResponse(body={"text": " recognized "})
        self.calls: list[tuple[str, dict]] = []

    def post(self, url: str, **kwargs: object) -> MockResponse:
        self.calls.append((url, kwargs))
        return self.response

    def get(self, url: str, **kwargs: object) -> MockResponse:
        self.calls.append((url, kwargs))
        return self.response


@run_async
async def test_transcribe_builds_wav_request_and_omits_unset_fields() -> None:
    session = MockSession(
        MockResponse(
            body={"text": "  hello  ", "usage": {"seconds": 1.2, "cost": 0.01}},
            headers={"X-Generation-Id": "generation-123"},
        )
    )
    client = OpenRouterSTTClient(
        session, "test-secret", "https://openrouter.ai/api/v1/"
    )

    result = await client.async_transcribe(
        b"wav-audio", model=DEFAULT_MODEL, temperature=None
    )

    assert result == "hello"
    url, request = session.calls[0]
    assert url == "https://openrouter.ai/api/v1/audio/transcriptions"
    assert request["headers"]["Authorization"] == "Bearer test-secret"
    assert request["headers"]["HTTP-Referer"] == "https://www.home-assistant.io"
    assert request["headers"]["X-Title"] == "Home Assistant OpenRouter STT"
    assert request["headers"]["Content-Type"] == "application/json"
    payload = request["json"]
    assert payload["model"] == DEFAULT_MODEL
    assert payload["input_audio"]["format"] == "wav"
    assert payload["input_audio"]["data"] == base64.b64encode(b"wav-audio").decode()
    assert not payload["input_audio"]["data"].startswith("data:")
    assert "language" not in payload
    assert "prompt" not in payload
    assert "temperature" not in payload
    assert "provider" not in payload


@run_async
async def test_transcribe_includes_optional_fields_and_zdr_only_when_enabled() -> None:
    session = MockSession()
    client = OpenRouterSTTClient(session, "test-secret", "https://openrouter.ai/api/v1")

    await client.async_transcribe(
        b"audio",
        model="some/model",
        language="zh",
        prompt="device names",
        temperature=0.4,
        zdr=True,
    )

    payload = session.calls[0][1]["json"]
    assert payload["language"] == "zh"
    assert payload["prompt"] == "device names"
    assert payload["temperature"] == 0.4
    assert payload["provider"] == {"zdr": True}


@pytest.mark.parametrize("status", [401, 403])
@run_async
async def test_transcribe_auth_errors(status: int) -> None:
    client = OpenRouterSTTClient(
        MockSession(MockResponse(status, {"error": {"message": "unauthorized"}})),
        "test-secret",
        "https://openrouter.ai/api/v1",
    )

    with pytest.raises(OpenRouterAuthError, match="unauthorized"):
        await client.async_transcribe(b"audio", model=DEFAULT_MODEL)


@run_async
async def test_transcribe_api_error() -> None:
    client = OpenRouterSTTClient(
        MockSession(MockResponse(400, {"error": {"message": "bad audio"}})),
        "test-secret",
        "https://openrouter.ai/api/v1",
    )

    with pytest.raises(OpenRouterSTTError, match="bad audio"):
        await client.async_transcribe(b"audio", model=DEFAULT_MODEL)


@run_async
async def test_transcribe_timeout() -> None:
    class TimeoutSession:
        def post(self, url: str, **kwargs: object) -> None:
            raise TimeoutError

    client = OpenRouterSTTClient(
        TimeoutSession(), "test-secret", "https://openrouter.ai/api/v1"
    )

    with pytest.raises(OpenRouterTimeoutError):
        await client.async_transcribe(b"audio", model=DEFAULT_MODEL)


@run_async
async def test_list_models_keeps_default_first_and_sorts_ids() -> None:
    session = MockSession(
        MockResponse(
            body={
                "data": [
                    {"id": "vendor/z-model", "name": "Z"},
                    {"id": "vendor/a-model", "name": "A"},
                    {"id": DEFAULT_MODEL, "name": "Default"},
                ]
            }
        )
    )
    client = OpenRouterSTTClient(session, "test-secret", "https://openrouter.ai/api/v1")

    models = await client.async_list_stt_models()

    assert models == [DEFAULT_MODEL, "vendor/a-model", "vendor/z-model"]
    assert session.calls[0][0] == "https://openrouter.ai/api/v1/models"
    assert session.calls[0][1]["params"] == {"output_modalities": "transcription"}
