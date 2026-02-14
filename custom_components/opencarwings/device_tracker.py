"""Device tracker platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.device_tracker import SourceType
from homeassistant.components.device_tracker.config_entry import TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, get_device_display_name
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS device trackers from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    # Track discovered VINs to prevent duplicates
    known_vins = set()

    def _add_entities_for_vin(vin: str, car_info: dict[str, Any]) -> None:
        """Add entities for a specific VIN."""
        entities = []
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
        
        if entities:
            async_add_entities(entities)
            known_vins.add(vin)

    # Add initial cars
    for vin, car_info in coordinator.data.items():
        _add_entities_for_vin(vin, car_info)

    # Listen for new cars
    @callback
    def _async_on_data_updated() -> None:
        """Handle data updates."""
        for vin, car_info in coordinator.data.items():
            if vin not in known_vins:
                _LOGGER.debug("Discovered new car %s in device_tracker platform", vin)
                _add_entities_for_vin(vin, car_info)

    entry.async_on_unload(coordinator.async_add_listener(_async_on_data_updated))

class OpenCarwingsDeviceTracker(CoordinatorEntity, TrackerEntity):
    """Representation of an OpenCARWINGS device tracker."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        car_info: dict[str, Any],
    ) -> None:
        """Initialize the device tracker."""
        super().__init__(coordinator)
        self._vin = vin
        self._car_info = car_info

        # Create car name for display
        device_display_name = get_device_display_name(car_info)

        # Create unique_id with VIN prefix
        self._attr_unique_id = f"{vin}_location"
        
        # Entity name (without device prefix - has_entity_name handles this)
        self._attr_name = "Location"
        self._attr_icon = "mdi:car-connected"

        # Set source type
        self._attr_source_type = SourceType.GPS
        
        # Create device info for proper device grouping
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            name=device_display_name,
            manufacturer=car_info.get('make', 'Nissan'),
            model=car_info.get('model', 'Leaf'),
            suggested_area="Garage" if car_info.get('location_home') else None,
        )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return super().available and self._vin in self.coordinator.data

    @property
    def _car_data(self) -> dict[str, Any]:
        """Get the latest car data."""
        try:
            return self.coordinator.data[self._vin]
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