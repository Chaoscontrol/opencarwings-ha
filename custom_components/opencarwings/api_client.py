"""API client for OpenCARWINGS."""
from __future__ import annotations

import asyncio
import logging
import random
from typing import Any, Dict, List
from urllib.parse import urlsplit

import aiohttp

from .const import DEFAULT_SERVER_URL

_LOGGER = logging.getLogger(__name__)


class OpenCarwingsApiClient:
    """Client for OpenCARWINGS API."""

    def __init__(
        self,
        api_key: str,
        server_url: str = DEFAULT_SERVER_URL,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Initialize the API client."""
        self.api_key = api_key
        self.server_url = server_url.rstrip("/")
        self._owns_session = session is None
        self.session = session or aiohttp.ClientSession()

    def _build_headers(self) -> dict[str, str]:
        """Build authorization headers for OpenCARWINGS API calls."""
        return {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "HomeAssistant-OpenCarwings/1.0",
        }

    def _is_dns_timeout_error(self, err: aiohttp.ClientError) -> bool:
        """Return True when this client error matches a DNS timeout pattern."""
        message = str(err).lower()
        if "dns" in message and "timeout" in message:
            return True

        dns_error_cls = getattr(aiohttp, "ClientConnectorDNSError", None)
        if dns_error_cls and isinstance(err, dns_error_cls):
            os_error = getattr(err, "os_error", None)
            if os_error and "timeout" in str(os_error).lower():
                return True
        return False

    async def _async_request_json(
        self,
        method: str,
        url: str,
        *,
        json_payload: dict[str, Any] | None = None,
    ) -> Any:
        """Send API request with retries and backoff for transient DNS timeout failures."""
        host = urlsplit(url).hostname or "unknown"
        path = urlsplit(url).path or "/"
        max_attempts = 3
        base_delay = 2.0
        jitter_max = 0.5

        for attempt in range(1, max_attempts + 1):
            try:
                async with asyncio.timeout(30):
                    async with self.session.request(
                        method,
                        url,
                        headers=self._build_headers(),
                        json=json_payload,
                    ) as response:
                        response.raise_for_status()
                        return await response.json()
            except aiohttp.ClientError as err:
                err_name = err.__class__.__name__
                if attempt < max_attempts and self._is_dns_timeout_error(err):
                    delay = (base_delay * (2 ** (attempt - 1))) + (random.random() * jitter_max)
                    _LOGGER.debug(
                        "OpenCARWINGS request DNS timeout; retrying host=%s path=%s "
                        "attempt=%s/%s delay=%.2fs error=%s",
                        host,
                        path,
                        attempt,
                        max_attempts,
                        delay,
                        err_name,
                    )
                    _LOGGER.debug(
                        "OpenCARWINGS DNS timeout details host=%s path=%s error=%s",
                        host,
                        path,
                        err,
                    )
                    await asyncio.sleep(delay)
                    continue

                _LOGGER.debug(
                    "OpenCARWINGS request failed without retry host=%s path=%s "
                    "attempt=%s/%s error=%s details=%s",
                    host,
                    path,
                    attempt,
                    max_attempts,
                    err_name,
                    err,
                )
                raise
            except asyncio.TimeoutError:
                _LOGGER.debug(
                    "OpenCARWINGS request timed out host=%s path=%s attempt=%s/%s",
                    host,
                    path,
                    attempt,
                    max_attempts,
                )
                raise

    async def async_get_car_data(self) -> Dict[str, Any]:
        """Get car data from OpenCARWINGS API."""
        url = f"{self.server_url}/api/car/"

        try:
            data = await self._async_request_json("GET", url)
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
            data = await self._async_request_json("GET", url)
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
            data = await self._async_request_json("GET", url)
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
            data = await self._async_request_json("GET", url)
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
            # Build the command payload
            command_payload = {
                "command_type": command_type,
            }

            if payload:
                command_payload.update(payload)

            data = await self._async_request_json("POST", url, json_payload=command_payload)

            # Verify success based on 'status' OR 'message' content
            is_success = (
                data.get("status") == "success" or
                "successfully" in str(data.get("message", "")).lower()
            )

            if is_success:
                _LOGGER.info("Command %s sent successfully to car %s", command_type, vin)
                return True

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
        """Process raw car data from /api/car/ into structured format (VINs only)."""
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
                    continue

                vin = car.get("vin", "unknown")
                if not vin or vin == "unknown":
                    continue

                # Only return the VIN for the initial list
                # Detailed data will be fetched by _process_specific_car_data
                processed_data[vin] = {
                    "vin": vin
                }

        except Exception as err:
            _LOGGER.error("Error processing car data: %s", err)
            return {}

        return processed_data

    def _process_specific_car_data(self, raw_data: Any) -> Dict[str, Any]:
        """Process raw car data from /api/car/{vin}/ into structured format."""
        processed_data = {}
        
        # Remove sensitive sms_config if present
        if isinstance(raw_data, dict) and "sms_config" in raw_data:
            raw_data.pop("sms_config")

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
                "model": raw_data.get("model", "Leaf"),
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

                # Aggregated TCU config sensor
                "tcu_configuration": tcu_config.get("last_updated"),

                # TCU Configuration data as attributes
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

        _LOGGER.debug("Processed specific car data: %s", processed_data)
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
        if self._owns_session and not self.session.closed:
            await self.session.close()
