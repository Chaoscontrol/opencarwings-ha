"""Device tracker platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.device_tracker import SourceType
from homeassistant.components.device_tracker.config_entry import TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS device trackers from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    # Get initial car data
    car_data = coordinator.data

    entities = []

    # Create device tracker for each car with valid location data
    for vin, car_info in car_data.items():
        # Only create tracker if we have valid location data
        if (car_info.get("location_latitude") is not None and
            car_info.get("location_longitude") is not None):
            entities.append(
                OpenCarwingsDeviceTracker(
                    coordinator=coordinator,
                    vin=vin,
                    car_info=car_info,
                )
            )

    async_add_entities(entities)

class OpenCarwingsDeviceTracker(TrackerEntity):
    """Representation of an OpenCARWINGS device tracker."""

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        car_info: dict[str, Any],
    ) -> None:
        """Initialize the device tracker."""
        super().__init__()
        self._coordinator = coordinator
        self._vin = vin
        self._car_info = car_info

        # Extract car details for naming
        car_nickname = car_info.get('nickname', 'Vehicle')
        car_make = car_info.get('make', 'Nissan')
        car_model = car_info.get('model', 'Leaf')
        car_year = car_info.get('year', '')
        
        # Create car name for display
        if car_nickname and car_nickname != vin:
            device_display_name = car_nickname
        else:
            device_display_name = f"{car_make} {car_model}"
            if car_year:
                device_display_name += f" ({car_year})"

        # Create unique_id with VIN prefix
        self._attr_unique_id = f"{vin}_location"
        
        # Create entity name (display name) - proper capitalization
        self._attr_name = f"{device_display_name} Location"
        self._attr_icon = "mdi:car-connected"

        # Set source type
        self._attr_source_type = SourceType.GPS
        
        # Create device info for proper device grouping
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            name=device_display_name,
            manufacturer=car_make,
            model=car_model,
            suggested_area="Garage" if car_info.get('location_home') else None,
            sw_version=car_info.get('tcu_version'),
            via_device=(DOMAIN, vin),
        )

    @property
    def _car_data(self) -> dict[str, Any]:
        """Get the latest car data."""
        try:
            return self._coordinator.data[self._vin]
        except (KeyError, TypeError):
            return self._car_info

    @property
    def latitude(self) -> float | None:
        """Return latitude value."""
        try:
            val = self._car_data.get("location_latitude")
            return float(val) if val is not None else None
        except (ValueError, TypeError):
            return None

    @property
    def longitude(self) -> float | None:
        """Return longitude value."""
        try:
            val = self._car_data.get("location_longitude")
            return float(val) if val is not None else None
        except (ValueError, TypeError):
            return None

    @property
    def location_accuracy(self) -> int:
        """Return the location accuracy in meters."""
        val = self._car_data.get("location_accuracy")
        return int(val) if val is not None else 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the state attributes."""
        data = self._car_data
        return {
            "vin": self._vin,
            "make": data.get("make"),
            "model": data.get("model"),
            "year": data.get("year"),
            "navi_version": data.get("navi_version"),
            "map_version": data.get("map_version"),
            "tcu_version_navi": data.get("tcu_version"),
            "tcu_version_tcu": data.get("tcu_ver"),
            "vehicle_code1": data.get("vehicle_code1"),
            "vehicle_code2": data.get("vehicle_code2"),
            "vehicle_code3": data.get("vehicle_code3"),
            "vehicle_code4": data.get("vehicle_code4"),
            "tcu_id": data.get("tcu_model"),
            "navi_id": data.get("tcu_serial"),
            "sim_id": data.get("iccid"),
            "last_connection": data.get("last_connection"),
            "location_last_updated": data.get("location_last_updated"),
            "location_home": data.get("location_home"),
        }

    async def async_update(self) -> None:
        """Update the device tracker."""
        await self._coordinator.async_request_refresh()

        # Get updated data
        car_data = self._coordinator.data
        if self._vin in car_data:
            self._car_info = car_data[self._vin]