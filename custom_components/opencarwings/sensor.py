"""Sensor platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SENSOR_TYPES
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS sensors from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    # Check options first (for reconfiguration), then fall back to data
    distance_unit = entry.options.get("distance_unit", entry.data.get("distance_unit", "km"))

    # Get initial car data
    car_data = coordinator.data

    entities = []

    # Create sensors for each car
    for vin, car_info in car_data.items():
        for sensor_type, sensor_config in SENSOR_TYPES.items():
            # Check if the sensor type exists in car data and has a valid value
            if sensor_type in car_info and car_info[sensor_type] is not None:
                entities.append(
                    OpenCarwingsSensor(
                        coordinator=coordinator,
                        vin=vin,
                        car_info=car_info,
                        sensor_type=sensor_type,
                        sensor_config=sensor_config,
                        distance_unit=distance_unit,
                    )
                )

    async_add_entities(entities)


class OpenCarwingsSensor(CoordinatorEntity, SensorEntity):
    """Representation of an OpenCARWINGS sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        car_info: dict[str, Any],
        sensor_type: str,
        sensor_config: dict[str, Any],
        distance_unit: str = "km",
    ) -> None:
        """Initialize the sensor."""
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
        
        self._attr_native_unit_of_measurement = sensor_config["unit"]
        self._attr_icon = sensor_config["icon"]
        self._attr_device_class = sensor_config["device_class"]
        
        # Set state_class if defined
        if "state_class" in sensor_config:
            state_class_value = sensor_config["state_class"]
            if state_class_value == "measurement":
                self._attr_state_class = SensorStateClass.MEASUREMENT
            elif state_class_value == "total_increasing":
                self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            elif state_class_value == "total":
                self._attr_state_class = SensorStateClass.TOTAL
        
        # Apply distance unit settings
        if sensor_type == "odometer":
            self._attr_native_unit_of_measurement = distance_unit
        elif sensor_type in ["range_acon", "range_acoff"]:
            self._attr_suggested_unit_of_measurement = distance_unit
        
        # Set entity category if defined
        if "entity_category" in sensor_config:
            self._attr_entity_category = EntityCategory(sensor_config["entity_category"])

        # Set suggested display precision from config or defaults
        if "suggested_display_precision" in sensor_config:
            self._attr_suggested_display_precision = sensor_config["suggested_display_precision"]
        elif sensor_type in ["soc", "soc_display"]:
            self._attr_suggested_display_precision = 1
        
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
    def native_value(self) -> Any:
        """Return the state of the sensor."""
        # Always get the latest data from the coordinator
        try:
            latest_data = self.coordinator.data[self._vin]
        except (KeyError, TypeError):
            # Fallback if specific car data is missing but coordinator has data
            latest_data = self._car_info

        value = latest_data.get(self._sensor_type)

        # Parse timestamp string to datetime object if needed
        if (
            self._sensor_config.get("device_class") == "timestamp"
            and isinstance(value, str)
            and value
        ):
            return dt_util.parse_datetime(value)
            
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the state attributes."""
        # Get latest data
        try:
            latest_data = self.coordinator.data[self._vin]
        except (KeyError, TypeError):
            latest_data = self._car_info

        if self._sensor_type == "tcu_configuration":
            return {
                "tcu_dial_code": latest_data.get("tcu_dial_code"),
                "tcu_apn": latest_data.get("tcu_apn"),
                "tcu_apn_user": latest_data.get("tcu_apn_user"),
                "tcu_apn_password": latest_data.get("tcu_apn_password"),
                "tcu_dns1": latest_data.get("tcu_dns1"),
                "tcu_dns2": latest_data.get("tcu_dns2"),
                "tcu_server_url": latest_data.get("tcu_server_url"),
                "tcu_proxy_url": latest_data.get("tcu_proxy_url"),
                "tcu_connection_type": latest_data.get("tcu_connection_type"),
            }
        return {}