"""Config flow for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, DEFAULT_SERVER_URL, CONF_DISTANCE_UNIT, UNIT_SYSTEMS
from .api_client import OpenCarwingsApiClient

_LOGGER = logging.getLogger(__name__)

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenCARWINGS."""

    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_CLOUD_POLL

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_API_KEY): str,
                        vol.Required(CONF_URL, default=DEFAULT_SERVER_URL): str,
                        vol.Required(CONF_DISTANCE_UNIT, default="km"): vol.In(UNIT_SYSTEMS),
                    }
                ),
            )

        # Validate the configuration
        errors = {}

        try:
            # Test the API connection
            api_client = OpenCarwingsApiClient(
                user_input[CONF_API_KEY],
                user_input[CONF_URL]
            )

            # Test connection
            await api_client.async_get_car_data()

            # Close the test client
            await api_client.async_close()

            # Create config entry
            return self.async_create_entry(
                title="OpenCARWINGS",
                data={
                    "api_key": user_input[CONF_API_KEY],
                    "server_url": user_input[CONF_URL],
                    "distance_unit": user_input[CONF_DISTANCE_UNIT],
                },
            )

        except Exception as err:
            _LOGGER.error("Error during OpenCARWINGS configuration: %s", err)
            errors["base"] = "auth"
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_API_KEY): str,
                        vol.Required(CONF_URL, default=DEFAULT_SERVER_URL): str,
                        vol.Required(CONF_DISTANCE_UNIT, default="km"): vol.In(UNIT_SYSTEMS),
                    }
                ),
                errors=errors,
            )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle reauthentication."""
        return await self.async_step_user()