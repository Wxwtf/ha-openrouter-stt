"""Minimal Home Assistant modules for running focused tests outside HA."""

from __future__ import annotations

import importlib.util
import sys
import types
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Any

if importlib.util.find_spec("aiohttp") is None:
    aiohttp = types.ModuleType("aiohttp")

    class ClientError(Exception):
        pass

    class ClientTimeout:
        def __init__(self, total: int | float | None = None) -> None:
            self.total = total

    aiohttp.ClientError = ClientError
    aiohttp.ClientTimeout = ClientTimeout
    sys.modules["aiohttp"] = aiohttp


if importlib.util.find_spec("homeassistant") is None:
    homeassistant = types.ModuleType("homeassistant")
    homeassistant.__path__ = []
    sys.modules["homeassistant"] = homeassistant

    config_entries = types.ModuleType("homeassistant.config_entries")

    class ConfigEntry:
        @classmethod
        def __class_getitem__(cls, item: Any) -> type[ConfigEntry]:
            return cls

    config_entries.ConfigEntry = ConfigEntry
    sys.modules["homeassistant.config_entries"] = config_entries

    core = types.ModuleType("homeassistant.core")

    class HomeAssistant:
        pass

    core.HomeAssistant = HomeAssistant
    core.callback = lambda function: function
    sys.modules["homeassistant.core"] = core

    const = types.ModuleType("homeassistant.const")

    class Platform(StrEnum):
        STT = "stt"

    const.Platform = Platform
    sys.modules["homeassistant.const"] = const

    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    sys.modules["homeassistant.helpers"] = helpers

    aiohttp_client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    aiohttp_client.async_get_clientsession = lambda hass: None
    sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client

    device_registry = types.ModuleType("homeassistant.helpers.device_registry")

    class DeviceEntryType(StrEnum):
        SERVICE = "service"

    class DeviceInfo(dict):
        def __init__(self, **kwargs: Any) -> None:
            super().__init__(**kwargs)

    device_registry.DeviceEntryType = DeviceEntryType
    device_registry.DeviceInfo = DeviceInfo
    sys.modules["homeassistant.helpers.device_registry"] = device_registry

    entity_platform = types.ModuleType("homeassistant.helpers.entity_platform")
    entity_platform.AddEntitiesCallback = Any
    sys.modules["homeassistant.helpers.entity_platform"] = entity_platform

    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    sys.modules["homeassistant.components"] = components

    stt = types.ModuleType("homeassistant.components.stt")
    stt.__path__ = []
    sys.modules["homeassistant.components.stt"] = stt

    stt_const = types.ModuleType("homeassistant.components.stt.const")

    class AudioCodecs(StrEnum):
        PCM = "pcm"

    class AudioFormats(StrEnum):
        WAV = "wav"

    class AudioBitRates(int, Enum):
        BITRATE_16 = 16

    class AudioSampleRates(int, Enum):
        SAMPLERATE_16000 = 16000

    class AudioChannels(int, Enum):
        CHANNEL_MONO = 1

    class SpeechResultState(StrEnum):
        SUCCESS = "success"
        ERROR = "error"

    stt_const.AudioCodecs = AudioCodecs
    stt_const.AudioFormats = AudioFormats
    stt_const.AudioBitRates = AudioBitRates
    stt_const.AudioSampleRates = AudioSampleRates
    stt_const.AudioChannels = AudioChannels
    stt_const.SpeechResultState = SpeechResultState
    sys.modules["homeassistant.components.stt.const"] = stt_const

    stt_models = types.ModuleType("homeassistant.components.stt.models")

    @dataclass
    class SpeechMetadata:
        language: str
        format: AudioFormats
        codec: AudioCodecs
        bit_rate: AudioBitRates
        sample_rate: AudioSampleRates
        channel: AudioChannels

    @dataclass
    class SpeechResult:
        text: str | None
        result: SpeechResultState

    stt_models.SpeechMetadata = SpeechMetadata
    stt_models.SpeechResult = SpeechResult
    sys.modules["homeassistant.components.stt.models"] = stt_models

    stt_entity = types.ModuleType("homeassistant.components.stt.entity")

    class SpeechToTextEntity:
        pass

    stt_entity.SpeechToTextEntity = SpeechToTextEntity
    sys.modules["homeassistant.components.stt.entity"] = stt_entity
