"""Diagnostics support for OpenCARWINGS."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_API_KEY, CONF_SERVER_URL, DOMAIN

# Keys to redact from diagnostics
TO_REDACT = {
    CONF_API_KEY,
    CONF_SERVER_URL,
    "command_payload",
    "iccid",
    "location_latitude",
    "location_longitude",
    "nickname",
    "owner",
    "route_plans",
    "send_to_car_locations",
    "sms_config",
    "tcu_apn_user",
    "tcu_apn_password",
    "tcu_pass",
    "tcu_serial",
    "tcu_user",
    "timer_commands",
    "vehicle_code1",
    "vehicle_code2",
    "vehicle_code3",
    "vehicle_code4",
    "vin",
    "password",
    "token",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    car_data = {
        f"vehicle_{index}": async_redact_data(vehicle_data, TO_REDACT)
        for index, vehicle_data in enumerate(
            (coordinator.data or {}).values(),
            start=1,
        )
    }

    return {
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "entry_options": async_redact_data(dict(entry.options), TO_REDACT),
        "car_data": car_data,
    }
