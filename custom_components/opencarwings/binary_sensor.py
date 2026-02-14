"""Binary sensor platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, BINARY_SENSOR_TYPES, get_device_display_name
from .coordinator import OpenCarwingsDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS binary sensors from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    # Track discovered VINs to prevent duplicates
    known_vins = set()

    def _add_entities_for_vin(vin: str, car_info: dict[str, Any]) -> None:
        """Add entities for a specific VIN."""
        entities = []
        for sensor_type, sensor_config in BINARY_SENSOR_TYPES.items():
            # Check if the required data exists
            value_key = sensor_config["value_key"]
            if value_key in car_info and car_info[value_key] is not None:
                entities.append(
                    OpenCarwingsBinarySensor(
                        coordinator=coordinator,
                        vin=vin,
                        car_info=car_info,
                        sensor_type=sensor_type,
                        sensor_config=sensor_config,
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
                _LOGGER.debug("Discovered new car %s in binary_sensor platform", vin)
                _add_entities_for_vin(vin, car_info)

    entry.async_on_unload(coordinator.async_add_listener(_async_on_data_updated))


class OpenCarwingsBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Representation of an OpenCARWINGS binary sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        car_info: dict[str, Any],
        sensor_type: str,
        sensor_config: dict[str, Any],
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self._vin = vin
        self._car_info = car_info
        self._sensor_type = sensor_type
        self._sensor_config = sensor_config

        # Create car name for display (device name)
        device_display_name = get_device_display_name(car_info)

        # Create unique_id with VIN
        sensor_name_clean = sensor_config['name'].replace(' ', '_').lower()
        self._attr_unique_id = f"{vin}_{sensor_name_clean}"
        
        # Entity name (without device prefix - has_entity_name handles this)
        self._attr_name = sensor_config['name']
        self._attr_icon = sensor_config["icon"]
        self._attr_device_class = sensor_config["device_class"]
        
        # Create device info for proper device grouping
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            name=device_display_name,
            manufacturer=car_info.get('make', 'Nissan'),
            model=car_info.get('model', 'LEAF'),
            suggested_area="Garage" if car_info.get('location_home') else None,
        )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return super().available and self._vin in self.coordinator.data

    @property
    def is_on(self) -> bool | None:
        """Return true if the binary sensor is on."""
        # Always get the latest data from the coordinator
        try:
            latest_data = self.coordinator.data[self._vin]
        except (KeyError, TypeError):
            latest_data = self._car_info

        value_key = self._sensor_config["value_key"]
        raw_value = latest_data.get(value_key)

        if raw_value is None:
            return None

        # Direct boolean value
        if isinstance(raw_value, bool):
            return raw_value

        # String values that represent boolean states
        if isinstance(raw_value, str):
            return raw_value.lower() in ("true", "yes", "on", "1")

        return None
