"""Sensor platform for OpenCARWINGS integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SENSOR_TYPES
from .api_client import OpenCarwingsApiClient

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS sensors from a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    api_client = hass.data[DOMAIN][entry.entry_id]["api_client"]
    distance_unit = entry.data.get("distance_unit", "km")

    # Get initial car data
    car_data = coordinator.data

    entities = []

    # Create sensors for each car
    for vin, car_info in car_data.items():
        for sensor_type, sensor_config in SENSOR_TYPES.items():
            # Check if the sensor type exists in car data and has a valid value
            if sensor_type in car_info and car_info[sensor_type] is not None:
                # Skip location sensors if no valid coordinates
                if sensor_type in ["location_latitude", "location_longitude"] and car_info[sensor_type] is None:
                    continue

                entities.append(
                    OpenCarwingsSensor(
                        coordinator=coordinator,
                        api_client=api_client,
                        vin=vin,
                        car_info=car_info,
                        sensor_type=sensor_type,
                        sensor_config=sensor_config,
                        distance_unit=distance_unit,
                    )
                )

    async_add_entities(entities)

class OpenCarwingsSensor(CoordinatorEntity, SensorEntity, RestoreEntity):
    """Representation of an OpenCARWINGS sensor."""

    def __init__(
        self,
        coordinator,
        api_client: OpenCarwingsApiClient,
        vin: str,
        car_info: dict[str, Any],
        sensor_type: str,
        sensor_config: dict[str, Any],
        distance_unit: str = "km",
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._api_client = api_client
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
            car_name_clean = car_nickname.lower().replace(' ', '_')
        else:
            device_display_name = f"{car_make} {car_model}"
            if car_year:
                device_display_name += f" ({car_year})"
            car_name_clean = f"{car_make.lower()}_{car_model.lower()}"
            if car_year:
                car_name_clean += f"_{car_year}"

        # Create unique_id with VIN
        sensor_name_clean = sensor_config['name'].replace(' ', '_').lower()
        self._attr_unique_id = f"{vin}_{sensor_name_clean}"
        
        # Create entity name (display name) - proper capitalization
        self._attr_name = f"{device_display_name} {sensor_config['name']}"
        
        self._attr_native_unit_of_measurement = sensor_config["unit"]
        self._attr_icon = sensor_config["icon"]
        self._attr_native_unit_of_measurement = sensor_config["unit"]
        self._attr_icon = sensor_config["icon"]
        self._attr_device_class = sensor_config["device_class"]
        
        # Apply distance unit settings
        if sensor_type == "odometer":
            self._attr_native_unit_of_measurement = distance_unit
        elif sensor_type in ["range_acon", "range_acoff"]:
            self._attr_suggested_unit_of_measurement = distance_unit
        
        # Set entity category if defined
        if "entity_category" in sensor_config:
            self._attr_entity_category = EntityCategory(sensor_config["entity_category"])

        # Set suggested precision for battery
        if sensor_type in ["soc", "soc_display"]:
            self._attr_suggested_display_precision = 1
        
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

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()

        # Restore state on startup
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._attr_native_value = last_state.state
            _LOGGER.debug("Restored state for %s: %s", self._attr_name, self._attr_native_value)