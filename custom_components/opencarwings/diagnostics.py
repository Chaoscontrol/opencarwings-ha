"""Diagnostics support for OpenCARWINGS."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

# Keys to redact from diagnostics
TO_REDACT = {
    "api_key",
    "sms_config",
    "tcu_apn_password",
    "tcu_pass",
    "tcu_user",
    "password",
    "token",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    
    return {
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "car_data": async_redact_data(coordinator.data, TO_REDACT),
    }
