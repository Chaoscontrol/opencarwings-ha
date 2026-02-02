"""Constants for the OpenCARWINGS integration."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass

DOMAIN = "opencarwings"
DEFAULT_SCAN_INTERVAL = 5  # minutes
DEFAULT_SERVER_URL = "https://opencarwings.viaaq.eu"

# Configuration keys
CONF_API_KEY = "api_key"
CONF_SERVER_URL = "server_url"
CONF_DISTANCE_UNIT = "distance_unit"

UNIT_SYSTEMS = {
    "km": "Kilometers",
    "mi": "Miles",
}

# Binary sensor types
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

# Sensor types - Updated to match OpenAPI EVInfo and LocationInfo fields
SENSOR_TYPES = {
    # Battery and charging data
    "soc": {
        "name": "Battery Level (SoC)",
        "icon": "mdi:battery",
        "unit": "%",
        "device_class": "battery",
        "state_class": "measurement",
    },
    "soc_display": {
        "name": "Battery Level (Display)",
        "icon": "mdi:battery",
        "unit": "%",
        "device_class": "battery",
        "state_class": "measurement",
    },
    "range_acon": {
        "name": "Range (A/C On)",
        "icon": "mdi:map-marker-distance",
        "unit": "km",
        "device_class": "distance",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    "range_acoff": {
        "name": "Range (A/C Off)",
        "icon": "mdi:map-marker-distance",
        "unit": "km",
        "device_class": "distance",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    "charge_bars": {
        "name": "Battery Level (Bars)",
        "icon": "mdi:battery",
        "unit": "bars",
        "device_class": None,
        "state_class": "measurement",
    },
    "wh_content": {
        "name": "Battery Content",
        "icon": "mdi:battery-charging",
        "unit": "Wh",
        "device_class": "energy",
        "state_class": "total",
    },
    "cap_bars": {
        "name": "Capacity Bars",
        "icon": "mdi:battery-heart-variant",
        "unit": "bars",
        "device_class": None,
        "state_class": "measurement",
    },
    "gids": {
        "name": "GIDs",
        "icon": "mdi:gauge",
        "unit": None,
        "device_class": None,
        "state_class": "measurement",
    },
    "max_gids": {
        "name": "Max GIDs",
        "icon": "mdi:gauge",
        "unit": None,
        "device_class": None,
        "state_class": "measurement",
    },
    "soh": {
        "name": "Battery Health",
        "icon": "mdi:battery-heart",
        "unit": "%",
        "device_class": None,
        "state_class": "measurement",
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
        "state_class": "measurement",
    },
    "limit_chg_time": {
        "name": "Limit Charge Time",
        "icon": "mdi:timer-outline",
        "unit": "min",
        "device_class": "duration",
        "state_class": "measurement",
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
    "tcu_configuration": {
        "name": "TCU Configuration",
        "icon": "mdi:chip",
        "unit": None,
        "device_class": "timestamp",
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
        "state_class": "total_increasing",
        "suggested_display_precision": 0,
    },
    "signal_level": {
        "name": "Signal Level",
        "icon": "mdi:signal",
        "unit": None,
        "device_class": None,
        "entity_category": "diagnostic",
        "state_class": "measurement",
    },
    "carrier": {
        "name": "Carrier",
        "icon": "mdi:sim",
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
}


def get_device_display_name(car_info: dict) -> str:
    """Get the display name for a device."""
    car_nickname = car_info.get('nickname', 'Vehicle')
    car_make = car_info.get('make', 'Nissan')
    car_model = car_info.get('model', 'LEAF')
    car_year = car_info.get('year', '')
    
    if car_nickname and car_nickname != car_info.get('vin', ''):
        return car_nickname
    
    device_display_name = f"{car_make} {car_model}"
    if car_year:
        device_display_name += f" ({car_year})"
    return device_display_name