"""Constants for the OpenRouter STT integration."""

from typing import Final

DOMAIN: Final = "openrouter_stt"

DEFAULT_BASE_URL: Final = "https://openrouter.ai/api/v1"
DEFAULT_MODEL: Final = "qwen/qwen3-asr-1.7b"
DEFAULT_LANGUAGE_MODE: Final = "auto"
DEFAULT_TEMPERATURE: Final = 0.0
DEFAULT_TIMEOUT: Final = 30
DEFAULT_ZDR: Final = False

CONF_API_KEY: Final = "api_key"
CONF_BASE_URL: Final = "base_url"
CONF_MODEL: Final = "model"
CONF_LANGUAGE_MODE: Final = "language_mode"
CONF_CUSTOM_LANGUAGE: Final = "custom_language"
CONF_PROMPT: Final = "prompt"
CONF_TEMPERATURE: Final = "temperature"
CONF_ZDR: Final = "zdr"
CONF_TIMEOUT: Final = "timeout"
CONF_INITIAL_OPTIONS: Final = "_initial_options"

LANGUAGE_MODE_AUTO: Final = "auto"
LANGUAGE_MODE_ISO_639_1: Final = "iso_639_1"
LANGUAGE_MODE_CUSTOM: Final = "custom"
