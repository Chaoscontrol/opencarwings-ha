"""Tests for the OpenCARWINGS config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import aiohttp
import pytest
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    SOURCE_USER,
)
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from yarl import URL

from custom_components.opencarwings.const import (
    CONF_DISTANCE_UNIT,
    CONF_SERVER_URL,
    DOMAIN,
)


def _auth_error() -> aiohttp.ClientResponseError:
    """Return a realistic API authentication error."""
    url = URL("https://example.com/api/car/")
    return aiohttp.ClientResponseError(
        request_info=aiohttp.RequestInfo(
            url=url,
            method="GET",
            headers={},
            real_url=url,
        ),
        history=(),
        status=401,
        message="unauthorized",
        headers=None,
    )


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return an existing OpenCARWINGS config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="OpenCARWINGS",
        data={
            CONF_API_KEY: "old-key",
            CONF_SERVER_URL: "https://old.example.com",
            CONF_DISTANCE_UNIT: "km",
        },
    )


async def test_user_setup_normalizes_url_and_creates_entry(
    hass: HomeAssistant,
) -> None:
    """Successful setup should save normalized connection data."""
    with patch(
        "custom_components.opencarwings.config_flow."
        "OpenCarwingsApiClient.async_get_car_data",
        new=AsyncMock(return_value={}),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": SOURCE_USER},
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_API_KEY: " new-key ",
                CONF_SERVER_URL: "https://example.com/",
                CONF_DISTANCE_UNIT: "mi",
            },
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_API_KEY: "new-key",
        CONF_SERVER_URL: "https://example.com",
        CONF_DISTANCE_UNIT: "mi",
    }


async def test_reconfigure_updates_same_entry_and_reloads_once(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """Reconfigure should update the existing entry without replacing it."""
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        config_entry,
        options={CONF_DISTANCE_UNIT: "mi"},
    )
    original_entry_id = config_entry.entry_id
    registry = er.async_get(hass)
    registry_entry = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "VIN123_range_acoff",
        suggested_object_id="leaf_range",
        config_entry=config_entry,
    )
    original_entity_id = registry_entry.entity_id

    with (
        patch(
            "custom_components.opencarwings.config_flow."
            "OpenCarwingsApiClient.async_get_car_data",
            new=AsyncMock(return_value={}),
        ),
        patch.object(
            hass.config_entries,
            "async_reload",
            new=AsyncMock(return_value=True),
        ) as reload_entry,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": SOURCE_RECONFIGURE,
                "entry_id": config_entry.entry_id,
            },
        )
        assert result["type"] is FlowResultType.FORM
        defaults = result["data_schema"]({})
        assert defaults[CONF_API_KEY] == "old-key"
        assert defaults[CONF_SERVER_URL] == "https://old.example.com"
        assert defaults[CONF_DISTANCE_UNIT] == "mi"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_API_KEY: "new-key",
                CONF_SERVER_URL: "http://new.example.com/",
                CONF_DISTANCE_UNIT: "mi",
            },
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.entry_id == original_entry_id
    assert config_entry.data == {
        CONF_API_KEY: "new-key",
        CONF_SERVER_URL: "http://new.example.com",
        CONF_DISTANCE_UNIT: "mi",
    }
    assert config_entry.options == {}
    assert registry.async_get(original_entity_id) == registry_entry
    reload_entry.assert_awaited_once_with(original_entry_id)


@pytest.mark.parametrize(
    ("field", "submitted_value", "saved_value"),
    [
        (CONF_API_KEY, "replacement-key", "replacement-key"),
        (
            CONF_SERVER_URL,
            "https://replacement.example.com/",
            "https://replacement.example.com",
        ),
        (CONF_DISTANCE_UNIT, "mi", "mi"),
    ],
)
async def test_reconfigure_individual_setting_changes(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    field: str,
    submitted_value: str,
    saved_value: str,
) -> None:
    """Each setting should be independently updateable on the same entry."""
    config_entry.add_to_hass(hass)
    original_entry_id = config_entry.entry_id
    submitted = dict(config_entry.data)
    submitted[field] = submitted_value

    with (
        patch(
            "custom_components.opencarwings.config_flow."
            "OpenCarwingsApiClient.async_get_car_data",
            new=AsyncMock(return_value={}),
        ),
        patch.object(
            hass.config_entries,
            "async_reload",
            new=AsyncMock(return_value=True),
        ) as reload_entry,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": SOURCE_RECONFIGURE,
                "entry_id": config_entry.entry_id,
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], submitted
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert config_entry.entry_id == original_entry_id
    assert config_entry.data[field] == saved_value
    reload_entry.assert_awaited_once_with(original_entry_id)


async def test_invalid_reconfigure_keeps_working_entry(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """Rejected credentials must not overwrite the working entry."""
    config_entry.add_to_hass(hass)
    original_data = dict(config_entry.data)

    with patch(
        "custom_components.opencarwings.config_flow."
        "OpenCarwingsApiClient.async_get_car_data",
        new=AsyncMock(side_effect=_auth_error()),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": SOURCE_RECONFIGURE,
                "entry_id": config_entry.entry_id,
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_API_KEY: "bad-key",
                CONF_SERVER_URL: "https://example.com",
                CONF_DISTANCE_UNIT: "km",
            },
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert config_entry.data == original_data


async def test_unsafe_url_is_rejected_before_request(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """URLs containing credentials or query secrets should be rejected."""
    config_entry.add_to_hass(hass)
    request = AsyncMock(return_value={})

    with patch(
        "custom_components.opencarwings.config_flow."
        "OpenCarwingsApiClient.async_get_car_data",
        new=request,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": SOURCE_RECONFIGURE,
                "entry_id": config_entry.entry_id,
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_API_KEY: "key",
                CONF_SERVER_URL: "https://user:pass@example.com/?token=secret",
                CONF_DISTANCE_UNIT: "km",
            },
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_url"}
    request.assert_not_awaited()


async def test_reauth_updates_credentials_on_existing_entry(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """Reauthentication should update and reload the same entry."""
    config_entry.add_to_hass(hass)
    original_entry_id = config_entry.entry_id

    with (
        patch(
            "custom_components.opencarwings.config_flow."
            "OpenCarwingsApiClient.async_get_car_data",
            new=AsyncMock(return_value={}),
        ),
        patch.object(
            hass.config_entries,
            "async_reload",
            new=AsyncMock(return_value=True),
        ) as reload_entry,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": SOURCE_REAUTH,
                "entry_id": config_entry.entry_id,
            },
            data=dict(config_entry.data),
        )
        assert result["step_id"] == "reauth_confirm"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_API_KEY: "replacement-key",
                CONF_SERVER_URL: "https://new.example.com/",
            },
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.entry_id == original_entry_id
    assert config_entry.data == {
        CONF_API_KEY: "replacement-key",
        CONF_SERVER_URL: "https://new.example.com",
        CONF_DISTANCE_UNIT: "km",
    }
    reload_entry.assert_awaited_once_with(original_entry_id)
