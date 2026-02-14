"""Button entities for OpenCARWINGS."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, get_device_display_name
from .coordinator import OpenCarwingsDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

# Button configurations based on OpenCARWINGS API commands
BUTTON_TYPES = [
    {
        "key": "refresh_data",
        "name": "Refresh Data",
        "command_type": 1,
        "icon": "mdi:refresh",
    },
    {
        "key": "charge_start",
        "name": "Start Charging",
        "command_type": 2,
        "icon": "mdi:ev-station",
    },
    {
        "key": "ac_on",
        "name": "Start A/C",
        "command_type": 3,
        "icon": "mdi:air-conditioner",
    },
    {
        "key": "ac_off",
        "name": "Stop A/C",
        "command_type": 4,
        "icon": "mdi:air-conditioner",
    },
    {
        "key": "read_configuration",
        "name": "Read TCU Configuration",
        "command_type": 5,
        "icon": "mdi:cog",
    },
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OpenCARWINGS button entities from a config entry."""
    coordinator: OpenCarwingsDataUpdateCoordinator = hass.data[DOMAIN][
        entry.entry_id
    ]["coordinator"]

    # Track discovered VINs to prevent duplicates
    known_vins = set()

    def _add_entities_for_vin(vin: str, car_info: dict[str, Any]) -> None:
        """Add entities for a specific VIN."""
        entities = []
        # Get car metadata for device info
        # Create car name for display
        device_display_name = get_device_display_name(car_info)

        for button_config in BUTTON_TYPES:
            entities.append(
                OpenCarwingsButton(
                    coordinator=coordinator,
                    vin=vin,
                    button_config=button_config,
                    device_display_name=device_display_name,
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
                _LOGGER.debug("Discovered new car %s in button platform", vin)
                _add_entities_for_vin(vin, car_info)

    entry.async_on_unload(coordinator.async_add_listener(_async_on_data_updated))


class OpenCarwingsButton(CoordinatorEntity, ButtonEntity):
    """OpenCARWINGS button entity."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: OpenCarwingsDataUpdateCoordinator,
        vin: str,
        button_config: dict[str, Any],
        device_display_name: str,
        car_info: dict[str, Any],
    ) -> None:
        """Initialize the button entity."""
        super().__init__(coordinator)
        self._vin = vin
        self._button_config = button_config
        
        # Create unique_id with VIN
        button_name_clean = button_config["name"].replace(" ", "_").lower()
        self._attr_unique_id = f"{vin}_{button_name_clean}"
        
        # Entity name (without device prefix - has_entity_name handles this)
        self._attr_name = button_config["name"]
        self._attr_icon = button_config["icon"]
        
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            name=device_display_name,
            manufacturer=car_info.get("make", "Nissan"),
            model=car_info.get("model", "LEAF"),
            suggested_area="Garage",
        )

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return super().available and self._vin in self.coordinator.data

    async def async_press(self) -> None:
        """Handle button press."""
        try:
            success = await self.coordinator.api_client.async_send_command(
                self._vin, 
                self._button_config["command_type"],
                {"command": self._button_config["key"]}
            )
            
            if success:
                _LOGGER.info(
                    "Command '%s' sent successfully to car %s",
                    self._button_config["key"],
                    self._vin,
                )
                # Trigger a data refresh to get updated status
                await self.coordinator.async_request_refresh()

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
                    self._vin,
                )
                
        except Exception as err:
            _LOGGER.error(
                "Error sending command '%s' to car %s: %s",
                self._button_config["key"],
                self._vin,
                err,
            )