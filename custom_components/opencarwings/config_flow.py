"""Config flow for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, DEFAULT_SERVER_URL, CONF_DISTANCE_UNIT, UNIT_SYSTEMS
from .api_client import OpenCarwingsApiClient

_LOGGER = logging.getLogger(__name__)

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenCARWINGS."""

    VERSION = 1

    @staticmethod
    def _build_user_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
        """Build schema for the user step while preserving previous input."""
        defaults = defaults or {}
        return vol.Schema(
            {
                vol.Required(CONF_API_KEY, default=defaults.get(CONF_API_KEY, "")): str,
                vol.Required(
                    CONF_URL,
                    default=defaults.get(CONF_URL, DEFAULT_SERVER_URL),
                ): str,
                vol.Required(
                    CONF_DISTANCE_UNIT,
                    default=defaults.get(CONF_DISTANCE_UNIT, "km"),
                ): vol.In(UNIT_SYSTEMS),
            }
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=self._build_user_schema(),
            )

        # Validate the configuration
        errors = {}

        try:
            # Test the API connection
            api_client = OpenCarwingsApiClient(
                user_input[CONF_API_KEY],
                user_input[CONF_URL],
                session=async_get_clientsession(self.hass),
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
                data_schema=self._build_user_schema(user_input),
                errors=errors,
            )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle reauthentication."""
        return await self.async_step_user()

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        return OptionsFlowHandler(config_entry)


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for OpenCARWINGS."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            # Update the config entry with new options
            return self.async_create_entry(title="", data=user_input)

        # Get current values
        current_unit = self.config_entry.data.get("distance_unit", "km")

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_DISTANCE_UNIT,
                        default=current_unit,
                    ): vol.In(UNIT_SYSTEMS),
                }
            ),
        )
