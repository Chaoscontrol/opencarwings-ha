"""Config flow for the OpenCARWINGS integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api_client import OpenCarwingsApiClient
from .const import (
    CONF_DISTANCE_UNIT,
    CONF_SERVER_URL,
    DEFAULT_SERVER_URL,
    DOMAIN,
    UNIT_SYSTEMS,
)

_LOGGER = logging.getLogger(__name__)


class CannotConnect(Exception):
    """Raised when the OpenCARWINGS server cannot be reached."""


class InvalidAuth(Exception):
    """Raised when the OpenCARWINGS credentials are rejected."""


class InvalidServerUrl(Exception):
    """Raised when the configured server URL is unsafe or malformed."""


def _normalize_server_url(value: str) -> str:
    """Validate and normalize an OpenCARWINGS server URL."""
    server_url = value.strip()
    try:
        parsed = urlsplit(server_url)
        # Accessing port validates that it is numeric and in range.
        parsed.port
    except ValueError as err:
        raise InvalidServerUrl from err

    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise InvalidServerUrl

    path = parsed.path.rstrip("/")
    return urlunsplit((parsed.scheme.lower(), parsed.netloc, path, "", ""))


def _build_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    """Build the setup and reconfigure schema with suggested values."""
    return vol.Schema(
        {
            vol.Required(
                CONF_API_KEY,
                default=defaults.get(CONF_API_KEY, ""),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required(
                CONF_SERVER_URL,
                default=defaults.get(CONF_SERVER_URL, DEFAULT_SERVER_URL),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
            vol.Required(
                CONF_DISTANCE_UNIT,
                default=defaults.get(CONF_DISTANCE_UNIT, "km"),
            ): vol.In(UNIT_SYSTEMS),
        }
    )


def _build_reauth_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    """Build the reauthentication schema."""
    return vol.Schema(
        {
            vol.Required(
                CONF_API_KEY,
                default=defaults.get(CONF_API_KEY, ""),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required(
                CONF_SERVER_URL,
                default=defaults.get(CONF_SERVER_URL, DEFAULT_SERVER_URL),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        }
    )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenCARWINGS."""

    VERSION = 1

    async def _async_validate_input(
        self, user_input: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Normalize input and verify that the API accepts it."""
        api_key = str(user_input[CONF_API_KEY]).strip()
        if not api_key:
            raise InvalidAuth

        server_url = _normalize_server_url(str(user_input[CONF_SERVER_URL]))
        api_client = OpenCarwingsApiClient(
            api_key,
            server_url,
            session=async_get_clientsession(self.hass),
        )

        try:
            await api_client.async_get_car_data()
        except aiohttp.ClientResponseError as err:
            if err.status in {401, 403}:
                raise InvalidAuth from err
            raise CannotConnect from err
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise CannotConnect from err
        finally:
            await api_client.async_close()

        validated = {
            CONF_API_KEY: api_key,
            CONF_SERVER_URL: server_url,
        }
        if CONF_DISTANCE_UNIT in user_input:
            validated[CONF_DISTANCE_UNIT] = user_input[CONF_DISTANCE_UNIT]
        return validated

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle initial setup."""
        errors: dict[str, str] = {}
        defaults = user_input or {}

        if user_input is not None:
            try:
                data = await self._async_validate_input(user_input)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except InvalidServerUrl:
                errors["base"] = "invalid_url"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error during OpenCARWINGS setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(title="OpenCARWINGS", data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(defaults),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Update connection details and units without replacing the entry."""
        entry = self._get_reconfigure_entry()
        defaults = {
            **entry.data,
            CONF_DISTANCE_UNIT: entry.options.get(
                CONF_DISTANCE_UNIT,
                entry.data.get(CONF_DISTANCE_UNIT, "km"),
            ),
        }
        errors: dict[str, str] = {}

        if user_input is not None:
            defaults = user_input
            try:
                validated = await self._async_validate_input(user_input)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except InvalidServerUrl:
                errors["base"] = "invalid_url"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception(
                    "Unexpected error during OpenCARWINGS reconfiguration"
                )
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data={**entry.data, **validated},
                    options={},
                    reload_even_if_entry_is_unchanged=False,
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_schema(defaults),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> FlowResult:
        """Start reauthentication for an existing entry."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Validate replacement credentials and update the existing entry."""
        entry = self._get_reauth_entry()
        defaults = user_input or entry.data
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                validated = await self._async_validate_input(user_input)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except InvalidServerUrl:
                errors["base"] = "invalid_url"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception(
                    "Unexpected error during OpenCARWINGS reauthentication"
                )
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates=validated,
                    reload_even_if_entry_is_unchanged=False,
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_build_reauth_schema(defaults),
            errors=errors,
        )
