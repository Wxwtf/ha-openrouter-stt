"""OpenRouter STT integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OpenRouterSTTClient
from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_INITIAL_OPTIONS,
    DEFAULT_BASE_URL,
)

PLATFORMS = [Platform.STT]

type OpenRouterSTTConfigEntry = ConfigEntry[OpenRouterSTTClient]


async def async_setup_entry(
    hass: HomeAssistant, entry: OpenRouterSTTConfigEntry
) -> None:
    """Set up OpenRouter STT from a config entry."""
    if initial_options := entry.data.get(CONF_INITIAL_OPTIONS):
        hass.config_entries.async_update_entry(
            entry,
            data={
                key: value
                for key, value in entry.data.items()
                if key != CONF_INITIAL_OPTIONS
            },
            options=initial_options,
        )
    entry.runtime_data = OpenRouterSTTClient(
        async_get_clientsession(hass),
        entry.data[CONF_API_KEY],
        entry.data.get(CONF_BASE_URL, DEFAULT_BASE_URL),
    )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(
    hass: HomeAssistant, entry: OpenRouterSTTConfigEntry
) -> bool:
    """Unload OpenRouter STT."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(
    hass: HomeAssistant, entry: OpenRouterSTTConfigEntry
) -> None:
    """Reload the integration when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
