"""Binary sensor platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

# Binary sensor types - Updated to match OpenAPI EVInfo fields
BINARY_SENSOR_TYPES = {
    "charging": {
        "name": "Charging",
        "device_class": BinarySensorDeviceClass.BATTERY_CHARGING,
        "icon": "mdi:ev-station",
        "value_key": "charging",
    },
    "plugged_in": {
        "name": "Plugged In",
        "device_class": BinarySensorDeviceClass.PLUG,
        "icon": "mdi:power-plug",
        "value_key": "plugged_in",
    },
    "charge_finish": {
        "name": "Charge Complete",
        "device_class": BinarySensorDeviceClass.BATTERY_CHARGING,
        "icon": "mdi:battery-charging-100",
        "value_key": "charge_finish",
    },
    "quick_charging": {
        "name": "Quick Charging",
        "device_class": BinarySensorDeviceClass.BATTERY_CHARGING,
        "icon": "mdi:flash",
        "value_key": "quick_charging",
    },
    "ac_status": {
        "name": "A/C Active",
        "device_class": BinarySensorDeviceClass.RUNNING,
        "icon": "mdi:air-conditioner",
        "value_key": "ac_status",
    },
    "eco_mode": {
        "name": "Eco Mode",
        "device_class": None,
        "icon": "mdi:leaf",
        "value_key": "eco_mode",
    },
    "car_running": {
        "name": "Car Running",
        "device_class": BinarySensorDeviceClass.RUNNING,
        "icon": "mdi:car",
        "value_key": "car_running",
    },
    "batt_heater_status": {
        "name": "Battery Heater Active",
        "device_class": BinarySensorDeviceClass.RUNNING,
        "icon": "mdi:radiator",
        "value_key": "batt_heater_status",
    },
    "batt_heater_avail": {
        "name": "Battery Heater Available",
        "device_class": None,
        "icon": "mdi:radiator",
        "value_key": "batt_heater_avail",
    },
    "obc_6kw_avail": {
        "name": "OBC 6kW Available",
        "device_class": None,
        "icon": "mdi:lightning-bolt",
        "value_key": "obc_6kw_avail",
    },
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS binary sensors from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    # Get initial car data
    car_data = coordinator.data

    entities = []

    # Create binary sensors for each car
    for vin, car_info in car_data.items():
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

    async_add_entities(entities)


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

        # Extract car details for device info
        car_nickname = car_info.get('nickname', 'Vehicle')
        car_make = car_info.get('make', 'Nissan')
        car_model = car_info.get('model', 'LEAF')
        car_year = car_info.get('year', '')
        
        # Create car name for display (device name)
        if car_nickname and car_nickname != vin:
            device_display_name = car_nickname
        else:
            device_display_name = f"{car_make} {car_model}"
            if car_year:
                device_display_name += f" ({car_year})"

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
            manufacturer=car_make,
            model=car_model,
            suggested_area="Garage" if car_info.get('location_home') else None,
            sw_version=car_info.get('tcu_version'),
        )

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
