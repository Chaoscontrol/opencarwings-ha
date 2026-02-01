"""API client for OpenCARWINGS."""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

import aiohttp
import async_timeout

from .const import DEFAULT_SERVER_URL

_LOGGER = logging.getLogger(__name__)

class OpenCarwingsApiClient:
    """Client for OpenCARWINGS API."""

    def __init__(self, api_key: str, server_url: str = DEFAULT_SERVER_URL) -> None:
        """Initialize the API client."""
        self.api_key = api_key
        self.server_url = server_url.rstrip("/")
        self.session = aiohttp.ClientSession()

    async def async_get_car_data(self) -> Dict[str, Any]:
        """Get car data from OpenCARWINGS API."""
        url = f"{self.server_url}/api/car/"

        try:
            async with async_timeout.timeout(30):
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await self.session.get(url, headers=headers)
                response.raise_for_status()

                data = await response.json()
                return self._process_car_data(data)

        except aiohttp.ClientError as err:
            _LOGGER.error("Error communicating with OpenCARWINGS API: %s", err)
            raise
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while communicating with OpenCARWINGS API")
            raise
        except ValueError as err:
            _LOGGER.error("Error parsing OpenCARWINGS API response: %s", err)
            raise

    async def async_get_specific_car_data(self, vin: str) -> Dict[str, Any]:
        """Get specific car data from OpenCARWINGS API."""
        url = f"{self.server_url}/api/car/{vin}/"

        try:
            async with async_timeout.timeout(30):
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await self.session.get(url, headers=headers)
                response.raise_for_status()

                data = await response.json()
                return self._process_specific_car_data(data)

        except aiohttp.ClientError as err:
            _LOGGER.error("Error getting specific car data for VIN %s: %s", vin, err)
            raise
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while getting specific car data for VIN %s", vin)
            raise
        except ValueError as err:
            _LOGGER.error("Error parsing specific car response for VIN %s: %s", vin, err)
            raise

    async def async_get_car_alerts(self, vin: str) -> List[Dict[str, Any]]:
        """Get alerts for a specific vehicle."""
        url = f"{self.server_url}/api/alerts/{vin}/"

        try:
            async with async_timeout.timeout(30):
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await self.session.get(url, headers=headers)
                response.raise_for_status()

                data = await response.json()
                return data if isinstance(data, list) else []

        except aiohttp.ClientError as err:
            _LOGGER.error("Error getting alerts for VIN %s: %s", vin, err)
            return []
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while getting alerts for VIN %s", vin)
            return []
        except ValueError as err:
            _LOGGER.error("Error parsing alerts response for VIN %s: %s", vin, err)
            return []

    async def async_get_car_location(self, vin: str) -> Dict[str, Any]:
        """Get location probe data for a specific vehicle."""
        url = f"{self.server_url}/api/probe/location/{vin}/"

        try:
            async with async_timeout.timeout(30):
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json",
                }

                response = await self.session.get(url, headers=headers)
                response.raise_for_status()

                data = await response.json()
                return data if isinstance(data, dict) else {}

        except aiohttp.ClientError as err:
            _LOGGER.error("Error getting location for VIN %s: %s", vin, err)
            return {}
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while getting location for VIN %s", vin)
            return {}
        except ValueError as err:
            _LOGGER.error("Error parsing location response for VIN %s: %s", vin, err)
            return {}

    async def async_refresh_car_data(self, vin: str) -> bool:
        """Send refresh command to car."""
        return await self.async_send_command(vin, 1, {"command": "refresh"})

    async def async_send_command(self, vin: str, command_type: int, payload: dict[str, Any] = None) -> bool:
        """Send a command to the car."""
        url = f"{self.server_url}/api/command/{vin}/"

        try:
            async with async_timeout.timeout(30):
                headers = {
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json",
                }

                # Build the command payload
                command_payload = {
                    "command_type": command_type,
                }

                if payload:
                    command_payload.update(payload)

                response = await self.session.post(url, headers=headers, json=command_payload)
                response.raise_for_status()

                # Check if the command was successful
                data = await response.json()
                if data.get("status") == "success":
                    _LOGGER.info("Command %s sent successfully to car %s", command_type, vin)
                    return True
                else:
                    _LOGGER.warning("Command %s sent but response indicated issues: %s", command_type, data)
                    return False

        except aiohttp.ClientError as err:
            _LOGGER.error("Error sending command %s to car %s: %s", command_type, vin, err)
            return False
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while sending command %s to car %s", command_type, vin)
            return False
        except Exception as err:
            _LOGGER.error("Unexpected error sending command %s to car %s: %s", command_type, vin, err)
            return False

    def _process_car_data(self, raw_data: Any) -> Dict[str, Any]:
        """Process raw car data from /api/car/ into structured format."""
        processed_data = {}

        try:
            # Handle different API response formats
            if isinstance(raw_data, list):
                # Direct list of cars (CarSerializerList)
                cars = raw_data
            elif isinstance(raw_data, dict) and "results" in raw_data:
                # Dictionary with results key
                cars = raw_data["results"]
            elif isinstance(raw_data, dict):
                # Single car response
                cars = [raw_data]
            else:
                _LOGGER.error("Unexpected API response format: %s", type(raw_data))
                return processed_data

            # Process each car in the response
            for car in cars:
                if not isinstance(car, dict):
                    _LOGGER.warning("Skipping non-dict car data: %s", type(car))
                    continue

                vin = car.get("vin", "unknown")
                if not vin or vin == "unknown":
                    _LOGGER.warning("Car data missing VIN: %s", car)
                    continue

                # Extract ev_info data
                ev_info = car.get("ev_info", {})
                
                # Extract location data
                location_info = car.get("location", {})

                processed_data[vin] = {
                    # Basic vehicle info from CarSerializerList
                    "vin": vin,
                    "nickname": car.get("nickname"),
                    "make": car.get("make", "Nissan"),
                    "model": car.get("model", "LEAF"),
                    "year": car.get("year"),
                    "last_connection": car.get("last_connection"),
                    "carrier": car.get("carrier"),
                    "signal_level": car.get("signal_level"),
                    "odometer": car.get("odometer"),
                    "tcu_version": car.get("tcu_version"),

                    # EVInfo data - Battery and charging
                    "range_acon": ev_info.get("range_acon"),
                    "range_acoff": ev_info.get("range_acoff"),
                    "plugged_in": ev_info.get("plugged_in"),
                    "charging": ev_info.get("charging"),
                    "charge_finish": ev_info.get("charge_finish"),
                    "quick_charging": ev_info.get("quick_charging"),
                    "ac_status": ev_info.get("ac_status"),
                    "charge_bars": ev_info.get("charge_bars"),
                    "car_running": ev_info.get("car_running"),
                    "car_gear": ev_info.get("car_gear"),
                    "eco_mode": ev_info.get("eco_mode"),
                    "soh": ev_info.get("soh"),  # State of Health
                    "soc": ev_info.get("soc"),  # State of Charge
                    "soc_display": ev_info.get("soc_display"),
                    "wh_content": ev_info.get("wh_content"),
                    "cap_bars": ev_info.get("cap_bars"),
                    "gids": ev_info.get("gids"),
                    "counter": ev_info.get("counter"),
                    "max_gids": ev_info.get("max_gids"),
                    "full_chg_time": ev_info.get("full_chg_time"),
                    "limit_chg_time": ev_info.get("limit_chg_time"),
                    "obc_6kw": ev_info.get("obc_6kw"),
                    "param21": ev_info.get("param21"),
                    "force_soc_display": ev_info.get("force_soc_display"),
                    "obc_6kw_avail": ev_info.get("obc_6kw_avail"),
                    "batt_heater_avail": ev_info.get("batt_heater_avail"),
                    "batt_heater_status": ev_info.get("batt_heater_status"),
                    "last_updated": ev_info.get("last_updated"),

                    # LocationInfo data
                    "location_latitude": location_info.get("lat"),
                    "location_longitude": location_info.get("lon"),
                    "location_home": location_info.get("home"),
                    "location_last_updated": location_info.get("last_updated"),
                }

        except Exception as err:
            _LOGGER.error("Error processing car data: %s", err)
            _LOGGER.debug("Raw data that caused error: %s", raw_data)
            return {}

        return processed_data

    def _process_specific_car_data(self, raw_data: Any) -> Dict[str, Any]:
        """Process raw car data from /api/car/{vin}/ into structured format."""
        processed_data = {}

        try:
            if not isinstance(raw_data, dict):
                _LOGGER.error("Expected car data to be dict, got: %s", type(raw_data))
                return processed_data

            vin = raw_data.get("vin", "unknown")
            if not vin or vin == "unknown":
                _LOGGER.warning("Car data missing VIN: %s", raw_data)
                return processed_data

            # Extract nested data
            ev_info = raw_data.get("ev_info", {})
            location_info = raw_data.get("location", {})
            tcu_config = raw_data.get("tcu_configuration", {})

            processed_data[vin] = {
                # Car object data
                "id": raw_data.get("id"),
                "vin": vin,
                "nickname": raw_data.get("nickname"),
                "make": raw_data.get("make", "Nissan"),
                "model": raw_data.get("model", "LEAF"),
                "year": raw_data.get("year"),
                "color": raw_data.get("color"),
                "vehicle_code1": raw_data.get("vehicle_code1"),
                "vehicle_code2": raw_data.get("vehicle_code2"),
                "vehicle_code3": raw_data.get("vehicle_code3"),
                "vehicle_code4": raw_data.get("vehicle_code4"),
                "tcu_model": raw_data.get("tcu_model"),
                "tcu_serial": raw_data.get("tcu_serial"),
                "iccid": raw_data.get("iccid"),
                "tcu_ver": raw_data.get("tcu_ver"),
                "tcu_user": raw_data.get("tcu_user"),
                "tcu_pass": raw_data.get("tcu_pass"),
                "disable_auth": raw_data.get("disable_auth"),
                "periodic_refresh": raw_data.get("periodic_refresh"),
                "periodic_refresh_running": raw_data.get("periodic_refresh_running"),
                "command_id": raw_data.get("command_id"),
                "command_result": raw_data.get("command_result"),
                "command_requested": raw_data.get("command_requested"),
                "command_payload": raw_data.get("command_payload"),
                "command_type": raw_data.get("command_type"),
                "command_type_display": raw_data.get("command_type_display"),
                "command_result_display": raw_data.get("command_result_display"),
                "command_request_time": raw_data.get("command_request_time"),
                "last_connection": raw_data.get("last_connection"),
                "carrier": raw_data.get("carrier"),
                "signal_level": raw_data.get("signal_level"),
                "odometer": raw_data.get("odometer"),
                "navi_version": raw_data.get("navi_version"),
                "map_version": raw_data.get("map_version"),
                "tcu_version": raw_data.get("tcu_version"),
                "owner": raw_data.get("owner"),

                # TCU Configuration data
                "tcu_dial_code": tcu_config.get("dial_code"),
                "tcu_apn": tcu_config.get("apn"),
                "tcu_apn_user": tcu_config.get("apn_user"),
                "tcu_apn_password": tcu_config.get("apn_password"),
                "tcu_dns1": tcu_config.get("dns1"),
                "tcu_dns2": tcu_config.get("dns2"),
                "tcu_server_url": tcu_config.get("server_url"),
                "tcu_proxy_url": tcu_config.get("proxy_url"),
                "tcu_connection_type": tcu_config.get("connection_type"),
                "tcu_last_updated": tcu_config.get("last_updated"),

                # EVInfo data (same as list endpoint)
                "range_acon": ev_info.get("range_acon"),
                "range_acoff": ev_info.get("range_acoff"),
                "plugged_in": ev_info.get("plugged_in"),
                "charging": ev_info.get("charging"),
                "charge_finish": ev_info.get("charge_finish"),
                "quick_charging": ev_info.get("quick_charging"),
                "ac_status": ev_info.get("ac_status"),
                "charge_bars": ev_info.get("charge_bars"),
                "car_running": ev_info.get("car_running"),
                "car_gear": ev_info.get("car_gear"),
                "eco_mode": ev_info.get("eco_mode"),
                "soh": ev_info.get("soh"),
                "soc": ev_info.get("soc"),
                "soc_display": ev_info.get("soc_display"),
                "wh_content": ev_info.get("wh_content"),
                "cap_bars": ev_info.get("cap_bars"),
                "gids": ev_info.get("gids"),
                "counter": ev_info.get("counter"),
                "max_gids": ev_info.get("max_gids"),
                "full_chg_time": ev_info.get("full_chg_time"),
                "limit_chg_time": ev_info.get("limit_chg_time"),
                "obc_6kw": ev_info.get("obc_6kw"),
                "param21": ev_info.get("param21"),
                "force_soc_display": ev_info.get("force_soc_display"),
                "obc_6kw_avail": ev_info.get("obc_6kw_avail"),
                "batt_heater_avail": ev_info.get("batt_heater_avail"),
                "batt_heater_status": ev_info.get("batt_heater_status"),
                "ev_last_updated": ev_info.get("last_updated"),

                # LocationInfo data (same as list endpoint)
                "location_latitude": location_info.get("lat"),
                "location_longitude": location_info.get("lon"),
                "location_home": location_info.get("home"),
                "location_last_updated": location_info.get("last_updated"),

                # Additional arrays
                "send_to_car_locations": raw_data.get("send_to_car_location", []),
                "route_plans": raw_data.get("route_plans", []),
                "timer_commands": raw_data.get("timer_commands", []),
            }

        except Exception as err:
            _LOGGER.error("Error processing specific car data: %s", err)
            _LOGGER.debug("Raw data that caused error: %s", raw_data)
            return {}

        return processed_data

    def _safe_get(self, data: Dict[str, Any], *keys: str) -> Any:
        """Safely get nested dictionary values."""
        try:
            for key in keys:
                if isinstance(data, dict) and key in data:
                    data = data[key]
                else:
                    return None
            return data
        except (TypeError, KeyError):
            return None

    async def async_close(self) -> None:
        """Close the client session."""
        await self.session.close()