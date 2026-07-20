"""Data update coordinator for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api_client import OpenCarwingsApiClient
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class OpenCarwingsDataUpdateCoordinator(DataUpdateCoordinator):
    """Custom coordinator for OpenCARWINGS data updates."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        api_client: OpenCarwingsApiClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=config_entry,
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL),
        )
        self.api_client = api_client
        self._unsubscribe_refresh_listeners = []

    async def _async_update_data(self) -> dict:
        """Fetch data from OpenCARWINGS API."""
        _LOGGER.debug("Starting scheduled data update from OpenCARWINGS")
        try:
            # Get fresh data from API
            # We need to fetch the list first to get VINs
            car_list_data = await self.api_client.async_get_car_data()

            # Then fetch detailed data for each car to ensure we have all fields
            # (TCU details, etc. are only in the detail view)
            detailed_car_data = {}
            for vin in car_list_data:
                try:
                    detailed_data = (
                        await self.api_client.async_get_specific_car_data(vin)
                    )
                    # Use specific data if available, otherwise fallback to list data
                    if detailed_data and vin in detailed_data:
                        detailed_car_data[vin] = detailed_data[vin]
                    else:
                        detailed_car_data[vin] = car_list_data[vin]
                except aiohttp.ClientResponseError as car_err:
                    if car_err.status in {401, 403}:
                        raise
                    _LOGGER.error(
                        "Failed to get detailed info for car %s: %s", vin, car_err
                    )
                    detailed_car_data[vin] = car_list_data[vin]
                except Exception as car_err:
                    _LOGGER.error(
                        "Failed to get detailed info for car %s: %s", vin, car_err
                    )
                    # Fallback to the list data we already have
                    detailed_car_data[vin] = car_list_data[vin]

            # Log successful update
            _LOGGER.debug(
                "Successfully updated OpenCARWINGS data: %s vehicles",
                len(detailed_car_data),
            )

            return detailed_car_data

        except aiohttp.ClientResponseError as err:
            if err.status in {401, 403}:
                raise ConfigEntryAuthFailed(
                    "OpenCARWINGS rejected the configured API key"
                ) from err
            raise UpdateFailed(
                f"OpenCARWINGS server returned HTTP {err.status}"
            ) from err
        except Exception as err:
            _LOGGER.debug(
                "OpenCARWINGS update failure type=%s details=%s",
                err.__class__.__name__,
                err,
                exc_info=True,
            )
            _LOGGER.error("Error updating OpenCARWINGS data: %s", err)
            raise UpdateFailed(f"Failed to update OpenCARWINGS data: {err}") from err

    async def async_refresh_car_data(self, vin: str) -> bool:
        """Manually refresh data for a specific car."""
        try:
            # Send refresh command to the specific car
            success = await self.api_client.async_refresh_car_data(vin)

            if success:
                # Force immediate update after successful refresh command
                await self.async_request_refresh()
                _LOGGER.info("Successfully triggered refresh for car %s", vin)
                return True
            else:
                _LOGGER.warning("Refresh command failed for car %s", vin)
                return False

        except Exception as err:
            _LOGGER.error("Error refreshing car %s: %s", vin, err)
            return False

    async def async_remove(self) -> None:
        """Clean up the coordinator."""
        # Close API client connection
        await self.api_client.async_close()

        # Clean up any listeners
        for unsubscribe in self._unsubscribe_refresh_listeners:
            unsubscribe()

        self._unsubscribe_refresh_listeners.clear()
