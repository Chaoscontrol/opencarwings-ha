"""Tests for OpenCARWINGS config-entry setup."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.opencarwings import async_setup_entry
from custom_components.opencarwings.const import (
    CONF_DISTANCE_UNIT,
    CONF_SERVER_URL,
    DOMAIN,
)


async def test_setup_migrates_legacy_distance_option(
    hass: HomeAssistant,
) -> None:
    """A legacy unit option should move into data on the same entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_API_KEY: "key",
            CONF_SERVER_URL: "https://example.com",
            CONF_DISTANCE_UNIT: "km",
        },
        options={CONF_DISTANCE_UNIT: "mi"},
    )
    entry.add_to_hass(hass)
    original_entry_id = entry.entry_id

    with (
        patch(
            "custom_components.opencarwings.OpenCarwingsDataUpdateCoordinator."
            "async_config_entry_first_refresh",
            new=AsyncMock(),
        ),
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new=AsyncMock(),
        ),
    ):
        assert await async_setup_entry(hass, entry) is True

    assert entry.entry_id == original_entry_id
    assert entry.data[CONF_DISTANCE_UNIT] == "mi"
    assert CONF_DISTANCE_UNIT not in entry.options
