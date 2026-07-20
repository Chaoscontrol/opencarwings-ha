"""Tests that OpenCARWINGS does not expose credential material."""

from __future__ import annotations

import json
import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.opencarwings.api_client import OpenCarwingsApiClient
from custom_components.opencarwings.const import CONF_SERVER_URL, DOMAIN
from custom_components.opencarwings.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.opencarwings.sensor import OpenCarwingsSensor


def test_processed_data_and_logs_exclude_tcu_credentials(caplog) -> None:
    """TCU usernames and passwords must not enter coordinator data or logs."""
    client = OpenCarwingsApiClient(
        "api-secret",
        "https://example.com",
        session=MagicMock(closed=False),
    )
    raw_data = {
        "vin": "VIN123",
        "tcu_user": "raw-tcu-user-secret",
        "tcu_pass": "raw-tcu-password-secret",
        "ev_info": {},
        "location": {},
        "tcu_configuration": {
            "apn": "internet",
            "apn_user": "apn-user-secret",
            "apn_password": "apn-password-secret",
        },
    }

    with caplog.at_level(logging.DEBUG):
        processed = client._process_specific_car_data(raw_data)

    serialized = json.dumps(processed)
    for secret in (
        "raw-tcu-user-secret",
        "raw-tcu-password-secret",
        "apn-user-secret",
        "apn-password-secret",
    ):
        assert secret not in serialized
        assert secret not in caplog.text


def test_tcu_entity_attributes_exclude_credentials() -> None:
    """The TCU configuration sensor must expose no usernames or passwords."""
    entity = object.__new__(OpenCarwingsSensor)
    entity._sensor_type = "tcu_configuration"
    entity._vin = "VIN123"
    entity._car_info = {}
    entity.coordinator = SimpleNamespace(
        data={
            "VIN123": {
                "tcu_apn": "internet",
                "tcu_apn_user": "apn-user-secret",
                "tcu_apn_password": "apn-password-secret",
                "tcu_dns1": "1.1.1.1",
            }
        }
    )

    attributes = entity.extra_state_attributes

    assert attributes["tcu_apn"] == "internet"
    assert "tcu_apn_user" not in attributes
    assert "tcu_apn_password" not in attributes
    assert "secret" not in json.dumps(attributes)


async def test_diagnostics_redact_credentials_and_personal_data(
    hass: HomeAssistant,
) -> None:
    """Downloaded diagnostics should redact connection and vehicle identity data."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_API_KEY: "api-key-secret",
            CONF_SERVER_URL: "https://private-server.example.com",
        },
        options={CONF_API_KEY: "legacy-option-secret"},
    )
    coordinator = SimpleNamespace(
        data={
            "VIN123": {
                "vin": "VIN123",
                "nickname": "private-nickname",
                "iccid": "private-sim-id",
                "location_latitude": 1.234,
                "location_longitude": 5.678,
                "tcu_apn_password": "apn-password-secret",
                "soc": 75,
            }
        }
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator
    }

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    serialized = json.dumps(diagnostics)

    assert diagnostics["car_data"]["vehicle_1"]["soc"] == 75
    for secret in (
        "api-key-secret",
        "legacy-option-secret",
        "private-server.example.com",
        "VIN123",
        "private-nickname",
        "private-sim-id",
        "apn-password-secret",
        "1.234",
        "5.678",
    ):
        assert secret not in serialized
