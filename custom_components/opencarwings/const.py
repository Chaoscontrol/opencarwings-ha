"""Constants for the OpenCARWINGS integration."""
from __future__ import annotations

DOMAIN = "opencarwings"
DEFAULT_SCAN_INTERVAL = 5  # minutes
DEFAULT_SERVER_URL = "https://opencarwings.viaaq.eu"

# Configuration keys
CONF_API_KEY = "api_key"
CONF_SERVER_URL = "server_url"

# Sensor types - Updated to match OpenAPI EVInfo and LocationInfo fields
SENSOR_TYPES = {
    # Battery and charging data
    "soc": {
        "name": "Battery Level",
        "icon": "mdi:battery",
        "unit": "%",
        "device_class": "battery",
    },
    "soc_display": {
        "name": "Battery Level (Display)",
        "icon": "mdi:battery",
        "unit": "%",
        "device_class": "battery",
    },
    "range_acon": {
        "name": "Range (A/C On)",
        "icon": "mdi:map-marker-distance",
        "unit": "km",
        "device_class": "distance",
    },
    "range_acoff": {
        "name": "Range (A/C Off)",
        "icon": "mdi:map-marker-distance",
        "unit": "km",
        "device_class": "distance",
    },
    "charge_bars": {
        "name": "Battery Level (Bars)",
        "icon": "mdi:battery",
        "unit": "bars",
        "device_class": None,
    },
    "wh_content": {
        "name": "Battery Content",
        "icon": "mdi:battery-charging",
        "unit": "Wh",
        "device_class": "energy",
    },
    "cap_bars": {
        "name": "Capacity Bars",
        "icon": "mdi:battery-heart-variant",
        "unit": "bars",
        "device_class": None,
    },
    "gids": {
        "name": "GIDs",
        "icon": "mdi:gauge",
        "unit": None,
        "device_class": None,
    },
    "max_gids": {
        "name": "Max GIDs",
        "icon": "mdi:gauge",
        "unit": None,
        "device_class": None,
    },
    "soh": {
        "name": "Battery Health",
        "icon": "mdi:battery-heart",
        "unit": "%",
        "device_class": None,
    },
    "car_gear": {
        "name": "Gear",
        "icon": "mdi:car-shift-pattern",
        "unit": None,
        "device_class": None,
    },
    "counter": {
        "name": "Counter",
        "icon": "mdi:counter",
        "unit": None,
        "device_class": None,
    },
    "full_chg_time": {
        "name": "Full Charge Time",
        "icon": "mdi:timer",
        "unit": "min",
        "device_class": "duration",
    },
    "limit_chg_time": {
        "name": "Limit Charge Time",
        "icon": "mdi:timer-outline",
        "unit": "min",
        "device_class": "duration",
    },
    "obc_6kw": {
        "name": "OBC 6kW",
        "icon": "mdi:lightning-bolt",
        "unit": None,
        "device_class": None,
    },
    "param21": {
        "name": "Parameter 21",
        "icon": "mdi:numeric",
        "unit": None,
        "device_class": None,
    },
    "periodic_refresh": {
        "name": "Periodic Refresh",
        "icon": "mdi:timer-refresh",
        "unit": "min",
        "device_class": "duration",
        "entity_category": "diagnostic",
    },
    "command_type_display": {
        "name": "Last Command Type",
        "icon": "mdi:text-short",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "command_result_display": {
        "name": "Last Command Result",
        "icon": "mdi:text-short",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },

    # Vehicle data and Diagnostics
    "odometer": {
        "name": "Odometer",
        "icon": "mdi:counter",
        "unit": "km",
        "device_class": "distance",
    },
    "signal_level": {
        "name": "Signal Level",
        "icon": "mdi:signal",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "carrier": {
        "name": "Carrier",
        "icon": "mdi:sim",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "tcu_version": {
        "name": "TCU Version",
        "icon": "mdi:chip",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "tcu_model": {
        "name": "TCU Model",
        "icon": "mdi:chip",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "tcu_serial": {
        "name": "TCU Serial",
        "icon": "mdi:barcode",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },
    "iccid": {
        "name": "ICCID",
        "icon": "mdi:sim-outline",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
    },

    # Timestamps
    "last_updated": {
        "name": "Last Updated",
        "icon": "mdi:clock",
        "unit": None,
        "device_class": "timestamp",
    },
    "ev_last_updated": {
        "name": "EV Info Last Updated",
        "icon": "mdi:clock-outline",
        "unit": None,
        "device_class": "timestamp",
        "entity_category": "diagnostic",
    },
    "location_last_updated": {
        "name": "Location Last Updated",
        "icon": "mdi:map-clock",
        "unit": None,
        "device_class": "timestamp",
        "entity_category": "diagnostic",
    },
    "last_connection": {
        "name": "Last Connection",
        "icon": "mdi:connection",
        "unit": None,
        "device_class": "timestamp",
        "entity_category": "diagnostic",
    }
}