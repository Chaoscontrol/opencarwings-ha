"""The OpenCARWINGS integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN
from .api_client import OpenCarwingsApiClient
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.BUTTON,
]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up OpenCARWINGS from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    # Initialize API client
    session = async_get_clientsession(hass)
    api_client = OpenCarwingsApiClient(
        entry.data["api_key"],
        entry.data["server_url"],
        session=session,
    )

    # Create data update coordinator
    coordinator = OpenCarwingsDataUpdateCoordinator(hass, entry, api_client)

    # Fetch initial data
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "api_client": api_client,
    }

    # Set up platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Reload entry when options update
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        # Clean up coordinator and API client
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["coordinator"].async_remove()
    return unload_ok


async def async_remove_config_entry_device(
    hass: HomeAssistant, config_entry: ConfigEntry, device_entry: dr.DeviceEntry
) -> bool:
    """Remove a config entry from a device."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]

    # Extract VIN from identifiers
    vin = None
    for identifier in device_entry.identifiers:
        if identifier[0] == DOMAIN:
            vin = identifier[1]
            break

    if vin is None:
        return True

    # Allow removal if car is not in latest API data
    return vin not in coordinator.data
