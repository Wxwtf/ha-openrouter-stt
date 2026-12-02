"""Config flow for OpenRouter STT."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    OpenRouterAuthError,
    OpenRouterSTTClient,
    OpenRouterSTTError,
)
from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_CUSTOM_LANGUAGE,
    CONF_INITIAL_OPTIONS,
    CONF_LANGUAGE_MODE,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_TEMPERATURE,
    CONF_TIMEOUT,
    CONF_ZDR,
    DEFAULT_BASE_URL,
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


def _settings_schema(
    models: list[str], values: Mapping[str, Any]
) -> vol.Schema:
    """Build the transcription settings form."""
    model_options = [
        DEFAULT_MODEL,
        *sorted(set(models) - {DEFAULT_MODEL}),
    ]
    current_model = values.get(CONF_MODEL, DEFAULT_MODEL)
    if current_model not in model_options:
        model_options.append(current_model)

    return vol.Schema(
        {
            vol.Required(
                CONF_MODEL,
                default=current_model,
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": model, "label": model} for model in model_options
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            ),
            vol.Required(
                CONF_LANGUAGE_MODE,
                default=values.get(CONF_LANGUAGE_MODE, DEFAULT_LANGUAGE_MODE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        LANGUAGE_MODE_AUTO,
                        LANGUAGE_MODE_ISO_639_1,
                        LANGUAGE_MODE_CUSTOM,
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_CUSTOM_LANGUAGE,
                default=values.get(CONF_CUSTOM_LANGUAGE, ""),
            ): selector.TextSelector(),
            vol.Optional(
                CONF_PROMPT,
                default=values.get(CONF_PROMPT, ""),
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Required(
                CONF_TEMPERATURE,
                default=values.get(CONF_TEMPERATURE, DEFAULT_TEMPERATURE),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.0,
                    max=1.0,
                    step=0.1,
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_ZDR,
                default=values.get(CONF_ZDR, DEFAULT_ZDR),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_TIMEOUT,
                default=values.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=5,
                    max=60,
                    step=1,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
    )


def _settings(data: dict[str, Any]) -> dict[str, Any]:
    """Return only supported transcription options."""
    return {
        CONF_MODEL: data.get(CONF_MODEL, DEFAULT_MODEL),
        CONF_LANGUAGE_MODE: data.get(CONF_LANGUAGE_MODE, DEFAULT_LANGUAGE_MODE),
        CONF_CUSTOM_LANGUAGE: data.get(CONF_CUSTOM_LANGUAGE, ""),
        CONF_PROMPT: data.get(CONF_PROMPT, ""),
        CONF_TEMPERATURE: data.get(CONF_TEMPERATURE, DEFAULT_TEMPERATURE),
        CONF_ZDR: data.get(CONF_ZDR, DEFAULT_ZDR),
        CONF_TIMEOUT: data.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
    }


class OpenRouterSTTConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenRouter STT."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._api_key = ""
        self._base_url = DEFAULT_BASE_URL
        self._models = [DEFAULT_MODEL]

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Ask for credentials and validate the connection."""
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY]
            base_url = (
                user_input.get(CONF_BASE_URL, DEFAULT_BASE_URL).strip()
                or DEFAULT_BASE_URL
            )
            client = OpenRouterSTTClient(
                async_get_clientsession(self.hass), api_key, base_url
            )
            try:
                self._models = await client.async_list_stt_models()
            except OpenRouterAuthError:
                errors["base"] = "invalid_auth"
            except OpenRouterSTTError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                self._api_key = api_key
                self._base_url = base_url
                return await self.async_step_configure()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Optional(
                        CONF_BASE_URL, default=DEFAULT_BASE_URL
                    ): selector.TextSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_configure(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Choose the default transcription settings."""
        if user_input is not None:
            return self.async_create_entry(
                title="OpenRouter STT",
                data={
                    CONF_API_KEY: self._api_key,
                    CONF_BASE_URL: self._base_url,
                    CONF_INITIAL_OPTIONS: _settings(user_input),
                },
            )

        return self.async_show_form(
            step_id="configure",
            data_schema=_settings_schema(self._models, {}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry
    ) -> OpenRouterSTTOptionsFlow:
        """Get the options flow."""
        return OpenRouterSTTOptionsFlow(config_entry)


class OpenRouterSTTOptionsFlow(config_entries.OptionsFlow):
    """Handle OpenRouter STT options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow."""
        self.config_entry = config_entry
        self._models = [DEFAULT_MODEL]

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Edit transcription options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=_settings(user_input))

        errors: dict[str, str] = {}
        client = OpenRouterSTTClient(
            async_get_clientsession(self.hass),
            self.config_entry.data[CONF_API_KEY],
            self.config_entry.data.get(CONF_BASE_URL, DEFAULT_BASE_URL),
        )
        try:
            self._models = await client.async_list_stt_models()
        except OpenRouterSTTError:
            errors["base"] = "cannot_connect"
        except Exception:
            errors["base"] = "unknown"

        return self.async_show_form(
            step_id="init",
            data_schema=_settings_schema(self._models, self.config_entry.options),
            errors=errors,
        )
