"""Tests for WAV handling, language selection, and STT processing."""

from __future__ import annotations

import asyncio
import io
import wave
from functools import wraps
from types import SimpleNamespace

import pytest
from homeassistant.components.stt.const import (
    AudioBitRates,
    AudioChannels,
    AudioCodecs,
    AudioFormats,
    AudioSampleRates,
    SpeechResultState,
)
from homeassistant.components.stt.models import SpeechMetadata

from custom_components.openrouter_stt.api import OpenRouterSTTError
from custom_components.openrouter_stt.const import (
    CONF_CUSTOM_LANGUAGE,
    CONF_LANGUAGE_MODE,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_TEMPERATURE,
    CONF_TIMEOUT,
    CONF_ZDR,
    LANGUAGE_MODE_AUTO,
    LANGUAGE_MODE_CUSTOM,
    LANGUAGE_MODE_ISO_639_1,
)
from custom_components.openrouter_stt.stt import OpenRouterSTTEntity


def run_async(function):
    """Run an async test without requiring a pytest async plugin."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        return asyncio.run(function(*args, **kwargs))

    return wrapper


def metadata(language: str = "en-US") -> SpeechMetadata:
    return SpeechMetadata(
        language=language,
        format=AudioFormats.WAV,
        codec=AudioCodecs.PCM,
        bit_rate=AudioBitRates.BITRATE_16,
        sample_rate=AudioSampleRates.SAMPLERATE_16000,
        channel=AudioChannels.CHANNEL_MONO,
    )


def entity(client: object, options: dict | None = None) -> OpenRouterSTTEntity:
    entry = SimpleNamespace(
        entry_id="test-entry",
        runtime_data=client,
        options=options or {},
    )
    return OpenRouterSTTEntity(entry)


def test_pcm_to_wav_wraps_raw_pcm_with_expected_header() -> None:
    wav_data = OpenRouterSTTEntity.pcm_to_wav(b"\x00\x01" * 10, metadata())

    with wave.open(io.BytesIO(wav_data), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getframerate() == 16000
        assert wav_file.readframes(10) == b"\x00\x01" * 10


def test_pcm_to_wav_does_not_wrap_existing_wav() -> None:
    wav_data = OpenRouterSTTEntity.pcm_to_wav(b"\x00\x00" * 8, metadata())

    assert OpenRouterSTTEntity.pcm_to_wav(wav_data, metadata()) is wav_data


@pytest.mark.parametrize(
    ("mode", "language", "custom", "expected"),
    [
        (LANGUAGE_MODE_AUTO, "zh-HK", "", None),
        (LANGUAGE_MODE_ISO_639_1, "zh-HK", "", "zh"),
        (LANGUAGE_MODE_ISO_639_1, "ja-JP", "", "ja"),
        (LANGUAGE_MODE_ISO_639_1, "zh_Hant", "", "zh"),
        (LANGUAGE_MODE_CUSTOM, "en-US", "  yue  ", "yue"),
        (LANGUAGE_MODE_CUSTOM, "en-US", "  ", None),
    ],
)
def test_resolve_language(mode: str, language: str, custom: str, expected: str | None):
    assert OpenRouterSTTEntity.resolve_language(
        language,
        {CONF_LANGUAGE_MODE: mode, CONF_CUSTOM_LANGUAGE: custom},
    ) == expected


@run_async
async def test_process_audio_stream_success_and_passes_options() -> None:
    class Client:
        async def async_transcribe(self, audio: bytes, **kwargs: object) -> str:
            with wave.open(io.BytesIO(audio), "rb") as wav_file:
                assert wav_file.getframerate() == 16000
            assert kwargs == {
                "model": "vendor/model",
                "language": None,
                "prompt": "friendly names",
                "temperature": 0.2,
                "zdr": True,
                "timeout": 12,
            }
            return "recognized speech"

    async def stream():
        yield b"\x00\x01" * 4
        yield b"\x02\x03" * 4

    stt_entity = entity(
        Client(),
        {
            CONF_MODEL: "vendor/model",
            CONF_LANGUAGE_MODE: LANGUAGE_MODE_AUTO,
            CONF_PROMPT: "friendly names",
            CONF_TEMPERATURE: 0.2,
            CONF_ZDR: True,
            CONF_TIMEOUT: 12,
        },
    )

    result = await stt_entity.async_process_audio_stream(metadata("zh-HK"), stream())

    assert result.text == "recognized speech"
    assert result.result == SpeechResultState.SUCCESS


@run_async
async def test_process_audio_stream_empty_audio_returns_error() -> None:
    class Client:
        async def async_transcribe(self, *args: object, **kwargs: object) -> str:
            raise AssertionError("transcribe must not be called")

    async def stream():
        if False:
            yield b""

    result = await entity(Client()).async_process_audio_stream(metadata(), stream())

    assert result.text is None
    assert result.result == SpeechResultState.ERROR


@run_async
async def test_process_audio_stream_api_failure_returns_error() -> None:
    class Client:
        async def async_transcribe(self, *args: object, **kwargs: object) -> str:
            raise OpenRouterSTTError("request failed")

    async def stream():
        yield b"\x00\x00"

    result = await entity(Client()).async_process_audio_stream(metadata(), stream())

    assert result.text is None
    assert result.result == SpeechResultState.ERROR
