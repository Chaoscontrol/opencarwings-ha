"""Sensor platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SENSOR_TYPES, get_device_display_name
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

    # Track discovered VINs to prevent duplicates
    known_vins = set()

    def _add_entities_for_vin(vin: str, car_info: dict[str, Any]) -> None:
        """Add entities for a specific VIN."""
        entities = []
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
                _LOGGER.debug("Discovered new car %s in sensor platform", vin)
                _add_entities_for_vin(vin, car_info)

    entry.async_on_unload(coordinator.async_add_listener(_async_on_data_updated))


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

        # Create car name for display (device name)
        device_display_name = get_device_display_name(car_info)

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
            manufacturer=car_info.get('make', 'Nissan'),
            model=car_info.get('model', 'LEAF'),
            suggested_area="Garage" if car_info.get('location_home') else None,
        )
    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return super().available and self._vin in self.coordinator.data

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

        # Patch for odometer returning -1 when car is off
        if (
            self._sensor_type == "odometer"
            and isinstance(value, (int, float))
            and value < 0
        ):
            return None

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