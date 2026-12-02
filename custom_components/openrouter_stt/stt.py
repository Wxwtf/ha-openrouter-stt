"""OpenRouter Speech-to-Text entity."""

from __future__ import annotations

import io
import logging
import wave
from collections.abc import AsyncIterable, Mapping
from typing import Any

from homeassistant.components.stt.const import (
    AudioBitRates,
    AudioChannels,
    AudioCodecs,
    AudioFormats,
    AudioSampleRates,
    SpeechResultState,
)
from homeassistant.components.stt.entity import SpeechToTextEntity
from homeassistant.components.stt.models import SpeechMetadata, SpeechResult
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenRouterSTTConfigEntry
from .api import OpenRouterSTTError
from .const import (
    CONF_CUSTOM_LANGUAGE,
    CONF_LANGUAGE_MODE,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_TEMPERATURE,
    CONF_TIMEOUT,
    CONF_ZDR,
    DEFAULT_LANGUAGE_MODE,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
    DEFAULT_TIMEOUT,
    DEFAULT_ZDR,
    DOMAIN,
    LANGUAGE_MODE_AUTO,
    LANGUAGE_MODE_CUSTOM,
    LANGUAGE_MODE_ISO_639_1,
)

_LOGGER = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = [
    "zh-HK",
    "zh-TW",
    "zh-CN",
    "zh",
    "yue",
    "ja-JP",
    "ja",
    "en-US",
    "en-GB",
    "en",
    "ko-KR",
    "fr-FR",
    "de-DE",
    "es-ES",
    "pt-BR",
    "it-IT",
    "ru-RU",
    "vi-VN",
    "th-TH",
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OpenRouterSTTConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the STT entity."""
    async_add_entities([OpenRouterSTTEntity(entry)])


class OpenRouterSTTEntity(SpeechToTextEntity):
    """Represent the OpenRouter speech-to-text engine."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry: OpenRouterSTTConfigEntry) -> None:
        """Initialize the STT entity."""
        self._entry = entry
        self._client = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_stt"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            entry_type=DeviceEntryType.SERVICE,
            manufacturer="OpenRouter",
            name="OpenRouter STT",
        )

    @property
    def supported_languages(self) -> list[str]:
        """Return languages accepted by the speech models."""
        return SUPPORTED_LANGUAGES

    @property
    def supported_formats(self) -> list[AudioFormats]:
        """Return supported audio formats."""
        return [AudioFormats.WAV]

    @property
    def supported_codecs(self) -> list[AudioCodecs]:
        """Return supported audio codecs."""
        return [AudioCodecs.PCM]

    @property
    def supported_bit_rates(self) -> list[AudioBitRates]:
        """Return supported audio bit rates."""
        return [AudioBitRates.BITRATE_16]

    @property
    def supported_sample_rates(self) -> list[AudioSampleRates]:
        """Return supported audio sample rates."""
        return [AudioSampleRates.SAMPLERATE_16000]

    @property
    def supported_channels(self) -> list[AudioChannels]:
        """Return supported audio channels."""
        return [AudioChannels.CHANNEL_MONO]

    @staticmethod
    def pcm_to_wav(audio_bytes: bytes, metadata: SpeechMetadata) -> bytes:
        """Wrap raw PCM bytes in a WAV container unless they already have one."""
        if audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
            return audio_bytes

        output = io.BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setnchannels(metadata.channel.value)
            wav_file.setsampwidth(metadata.bit_rate.value // 8)
            wav_file.setframerate(metadata.sample_rate.value)
            wav_file.writeframes(audio_bytes)
        return output.getvalue()

    @staticmethod
    def resolve_language(
        metadata_language: str, options: Mapping[str, Any]
    ) -> str | None:
        """Resolve the configured language handling mode."""
        language_mode = options.get(CONF_LANGUAGE_MODE, DEFAULT_LANGUAGE_MODE)
        if language_mode == LANGUAGE_MODE_AUTO:
            return None
        if language_mode == LANGUAGE_MODE_ISO_639_1:
            primary_language = metadata_language.replace("_", "-").split("-", 1)[0]
            return primary_language.lower() or None
        if language_mode == LANGUAGE_MODE_CUSTOM:
            custom_language = options.get(CONF_CUSTOM_LANGUAGE, "")
            return custom_language.strip() or None
        return None

    async def async_process_audio_stream(
        self, metadata: SpeechMetadata, stream: AsyncIterable[bytes]
    ) -> SpeechResult:
        """Transcribe a speech stream."""
        try:
            audio = bytearray()
            async for chunk in stream:
                audio.extend(chunk)
            if not audio:
                _LOGGER.warning("OpenRouter STT received an empty audio stream")
                return SpeechResult(None, SpeechResultState.ERROR)

            options = self._entry.options
            text = await self._client.async_transcribe(
                self.pcm_to_wav(bytes(audio), metadata),
                model=options.get(CONF_MODEL, DEFAULT_MODEL),
                language=self.resolve_language(metadata.language, options),
                prompt=options.get(CONF_PROMPT, ""),
                temperature=options.get(CONF_TEMPERATURE, DEFAULT_TEMPERATURE),
                zdr=options.get(CONF_ZDR, DEFAULT_ZDR),
                timeout=options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
            )
        except OpenRouterSTTError as err:
            _LOGGER.error(
                "OpenRouter STT transcription request failed (%s)",
                type(err).__name__,
            )
            return SpeechResult(None, SpeechResultState.ERROR)
        except Exception as err:
            _LOGGER.error(
                "Unexpected error during OpenRouter STT transcription (%s)",
                type(err).__name__,
            )
            return SpeechResult(None, SpeechResultState.ERROR)

        return SpeechResult(text, SpeechResultState.SUCCESS)
