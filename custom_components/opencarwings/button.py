"""Button entities for OpenCARWINGS."""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS button entities from a config entry."""
    coordinator: OpenCarwingsDataUpdateCoordinator = hass.data[DOMAIN][
        config_entry.entry_id
    ]["coordinator"]

    entities = []

    # Create button entities for each car
    for vin, car_data in coordinator.data.items():
        # Get car metadata for device info
        car_make = car_data.get("make", "Nissan")
        car_model = car_data.get("model", "LEAF")
        car_year = car_data.get("year")
        car_nickname = car_data.get("nickname")

        # Create car name for display
        if car_nickname and car_nickname != vin:
            device_display_name = car_nickname
            car_name_clean = car_nickname.lower().replace(" ", "_")
        else:
            device_display_name = f"{car_make} {car_model}"
            if car_year:
                device_display_name += f" ({car_year})"
            car_name_clean = f"{car_make.lower()}_{car_model.lower()}"
            if car_year:
                car_name_clean += f"_{car_year}"

        # Define button configurations based on OpenCARWINGS API commands
        button_configs = [
            {
                "key": "refresh_data",
                "name": "Refresh Data",
                "command_type": 1,
                "icon": "mdi:refresh",
                "description": "Trigger a manual refresh of car data",
            },
            {
                "key": "charge_start",
                "name": "Start Charging",
                "command_type": 2,
                "icon": "mdi:ev-station",
                "description": "Start charging the vehicle",
            },
            {
                "key": "ac_on",
                "name": "Start A/C",
                "command_type": 3,
                "icon": "mdi:air-conditioner",
                "description": "Start air conditioning",
            },
            {
                "key": "ac_off",
                "name": "Stop A/C",
                "command_type": 4,
                "icon": "mdi:air-conditioner",
                "description": "Stop air conditioning",
            },
            {
                "key": "read_configuration",
                "name": "Read Configuration",
                "command_type": 5,
                "icon": "mdi:cog",
                "description": "Read vehicle configuration",
            },
        ]

        for button_config in button_configs:
            button_name_clean = button_config["name"].replace(" ", "_").lower()
            # Entity name (display name) - proper capitalization
            entity_name = f"{device_display_name} {button_config['name']}"
            # Entity ID (unique_id) - VIN prefix
            entity_id = f"{vin}_{button_name_clean}"

            entity = OpenCarwingsButton(
                coordinator=coordinator,
                vin=vin,
                button_config=button_config,
                device_display_name=device_display_name,
                car_make=car_make,
                car_model=car_model,
                car_year=car_year,
                car_nickname=car_nickname,
                entity_name=entity_name,
                entity_id=entity_id,
            )

            entities.append(entity)

    async_add_entities(entities)


class OpenCarwingsButton(ButtonEntity):
    """OpenCARWINGS button entity."""

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        button_config: Dict[str, Any],
        device_display_name: str,
        car_make: str,
        car_model: str,
        car_year: str | None,
        car_nickname: str | None,
        entity_name: str,
        entity_id: str,
    ) -> None:
        """Initialize the button entity."""
        self.coordinator = coordinator
        self.vin = vin
        self._button_config = button_config
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            name=device_display_name,
            manufacturer=car_make,
            model=car_model,
            suggested_area="Garage",
            via_device=(DOMAIN, vin),
        )
        self._attr_unique_id = entity_id
        self._attr_name = entity_name
        self._attr_icon = button_config["icon"]

    async def async_press(self) -> None:
        """Handle button press."""
        try:
            success = await self.coordinator.api_client.async_send_command(
                self.vin, 
                self._button_config["command_type"],
                {"command": self._button_config["key"]}
            )
            
            if success:
                _LOGGER.info(
                    "Command '%s' sent successfully to car %s",
                    self._button_config["key"],
                    self.vin,
                )
                # Trigger a data refresh to get updated status
                await self.coordinator.async_refresh_car_data(self.vin)

                # Schedule delayed refreshes to catch status updates
                async def delayed_refresh(_):
                    """Refresh data after delay."""
                    await self.coordinator.async_request_refresh()
                
                async_call_later(self.hass, 30, delayed_refresh)
                async_call_later(self.hass, 60, delayed_refresh)
            else:
                _LOGGER.error(
                    "Failed to send command '%s' to car %s",
                    self._button_config["key"],
                    self.vin,
                )
                
        except Exception as err:
            _LOGGER.error(
                "Error sending command '%s' to car %s: %s",
                self._button_config["key"],
                self.vin,
                err,
            )