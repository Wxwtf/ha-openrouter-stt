"""Async client for the OpenRouter Speech-to-Text API."""

from __future__ import annotations

import base64
import logging
from typing import Any

import aiohttp

from .const import DEFAULT_MODEL

_LOGGER = logging.getLogger(__name__)

_HEADERS = {
    "HTTP-Referer": "https://www.home-assistant.io",
    "X-Title": "Home Assistant OpenRouter STT",
}


class OpenRouterSTTError(Exception):
    """Base exception for OpenRouter STT errors."""


class OpenRouterAuthError(OpenRouterSTTError):
    """Raised when OpenRouter rejects the API key."""


class OpenRouterTimeoutError(OpenRouterSTTError):
    """Raised when an OpenRouter request times out."""


class OpenRouterSTTClient:
    """Client for OpenRouter's audio transcription endpoint."""

    def __init__(
        self, session: aiohttp.ClientSession, api_key: str, base_url: str
    ) -> None:
        """Initialize the OpenRouter client."""
        self._session = session
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    @property
    def _auth_headers(self) -> dict[str, str]:
        """Return headers shared by OpenRouter requests."""
        return {
            **_HEADERS,
            "Authorization": f"Bearer {self._api_key}",
        }

    async def async_list_stt_models(self) -> list[str]:
        """List available transcription models, with a known fallback first."""
        try:
            async with self._session.get(
                f"{self._base_url}/models",
                params={"output_modalities": "transcription"},
                headers=self._auth_headers,
            ) as response:
                await self._raise_for_status(response)
                result = await response.json()
        except TimeoutError as err:
            raise OpenRouterTimeoutError(
                "Timed out listing transcription models"
            ) from err
        except aiohttp.ClientError as err:
            raise OpenRouterSTTError("Unable to connect to OpenRouter") from err
        except (TypeError, ValueError) as err:
            raise OpenRouterSTTError("OpenRouter returned invalid model data") from err

        model_data = result.get("data") if isinstance(result, dict) else None
        if not isinstance(model_data, list):
            raise OpenRouterSTTError("OpenRouter returned invalid model data")

        model_ids = {
            item["id"]
            for item in model_data
            if isinstance(item, dict)
            and isinstance(item.get("id"), str)
            and item["id"]
        }
        model_ids.discard(DEFAULT_MODEL)
        return [DEFAULT_MODEL, *sorted(model_ids)]

    async def async_transcribe(
        self,
        audio_wav: bytes,
        *,
        model: str,
        language: str | None = None,
        prompt: str = "",
        temperature: float | None = 0.0,
        zdr: bool = False,
        timeout: int = 30,
    ) -> str:
        """Transcribe WAV audio with OpenRouter."""
        payload: dict[str, Any] = {
            "model": model,
            "input_audio": {
                "data": base64.b64encode(audio_wav).decode("ascii"),
                "format": "wav",
            },
        }
        if language:
            payload["language"] = language
        if prompt:
            payload["prompt"] = prompt
        if temperature is not None:
            temperature = float(temperature)
            if not 0.0 <= temperature <= 1.0:
                raise OpenRouterSTTError("Temperature must be between 0.0 and 1.0")
            payload["temperature"] = temperature
        if zdr:
            payload["provider"] = {"zdr": True}

        headers = {
            **self._auth_headers,
            "Content-Type": "application/json",
        }
        try:
            async with self._session.post(
                f"{self._base_url}/audio/transcriptions",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as response:
                await self._raise_for_status(response)
                result = await response.json()
        except TimeoutError as err:
            raise OpenRouterTimeoutError("OpenRouter transcription timed out") from err
        except aiohttp.ClientError as err:
            raise OpenRouterSTTError("Unable to connect to OpenRouter") from err
        except (TypeError, ValueError) as err:
            raise OpenRouterSTTError("OpenRouter returned an invalid response") from err

        text = result.get("text") if isinstance(result, dict) else None
        if not isinstance(text, str):
            raise OpenRouterSTTError(
                "OpenRouter response did not contain transcription text"
            )

        _LOGGER.debug(
            "OpenRouter transcription completed (generation_id=%s, usage=%s)",
            response.headers.get("X-Generation-Id"),
            result.get("usage"),
        )
        return text.strip()

    async def _raise_for_status(self, response: aiohttp.ClientResponse) -> None:
        """Raise an integration error for unsuccessful API responses."""
        if response.status == 200:
            return

        detail = "No error details provided"
        try:
            body = await response.json(content_type=None)
            if isinstance(body, dict):
                error = body.get("error")
                if isinstance(error, dict):
                    detail = str(error.get("message") or detail)
                elif error:
                    detail = str(error)
        except (aiohttp.ClientError, TypeError, ValueError):
            try:
                detail = (await response.text()).strip() or detail
            except aiohttp.ClientError:
                pass

        message = f"OpenRouter returned HTTP {response.status}: {detail}"
        if response.status in (401, 403):
            raise OpenRouterAuthError(message)
        raise OpenRouterSTTError(message)
