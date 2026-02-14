# OpenCARWINGS Home Assistant Integration

A Home Assistant integration for OpenCARWINGS that provides real-time data from your Nissan LEAF or other supported electric vehicles.

## Features

- **Real-time vehicle data**: Battery level, range, charging status, and more
- **Multiple vehicle support**: Handles multiple cars in your account automatically
- **Automatic updates**: Polls data from OpenCARWINGS every 5 minutes
- **Auto-Refresh**: Automatically polls for updates 30s and 60s after sending a command
- **Control**: Start A/C, start/stop charging, and refresh data from the car.
- **Flexible**: Works with the public OpenCarwings server or your own custom instance.
- **Device Tracker**: GPS location with detailed vehicle attributes
- **Configurable Units**: Choose between Kilometers and Miles during setup (affects Odometer entity)

## Installation

### HACS (Recommended)

1. Install HACS if you haven't already
2. Add `https://github.com/Chaoscontrol/opencarwings-ha` as a custom repository in HACS
3. Install the "OpenCARWINGS" integration
4. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/opencarwings` directory to your Home Assistant `custom_components` directory
2. Restart Home Assistant

## Monitoring & Updates

### How Polling Works
This integration relies on the OpenCARWINGS API, which is a bridge to the OCW and the car.
1. **Periodic Polling**: The integration checks OpenCARWINGS for new data every **5 minutes**.
2. **Post-Command Polling**: When you send a command (like "Start Charging"), the integration automatically checks for updates 30 seconds and 60 seconds later to capture the new status.
3. **Dynamic Discovery**: If you add a new car to your account, it will be automatically detected during a periodic refresh. A new device and all its sensors will show up in Home Assistant automatically, no restart required.

### Handling Removed Vehicles
If a car is removed from your OpenCARWINGS account:
1. All associated entities in Home Assistant will be marked as **Unavailable**.
2. This preserves your historical data (energy usage, location history, etc.).
3. If you wish to permanently remove the car from Home Assistant, you can use the **Delete** button on the Device page (3 dots). This option only becomes available when the car is no longer present in the API data.

> **Note**: The car itself may take a minute or two to wake up and report new data to the server. If "Last Updated" doesn't change immediately, it means the car hasn't reported in yet.


## Entities Breakdown

### Sensors
These entities show the current state of your vehicle.

| Entity Name | Description | Unit |
| :--- | :--- | :--- |
| **Battery Level (SoC)** | High-precision battery percentage | % |
| **Battery Level (Display)** | Estimated battery percentage shown on dash | % |
| **Range (A/C On)** | Driving range with Climate Control ON | km/mi |
| **Range (A/C Off)** | Driving range with Climate Control OFF | km/mi |
| **Odometer** | Total distance traveled | km/mi |
| **State of Health (SOH)** | Battery health relative to new | % |
| **Charging Time (Full)** | Time to reach 100% (6kW) | min |
| **Charging Time (Limit)** | Time to reach limit (if set) | min |
| **Battery Capacity** | Energy content remaining | Wh |
| **Battery Bars** | SoC displayed as 0-12 bars | bars |
| **Capacity Bars** | Health displayed as 0-12 bars | bars |
| **GIDs / Max GIDs** | Internal energy units | GID |
| **Timestamps** | Last Connection, EV Info Updated, Location Updated | Time |
| **TCU Configuration** | Diagnostic info (Sim ID, Signal, Carrier) | - |

### Binary Sensors
Simple "Yes/No" indicators.

| Entity Name | Description |
| :--- | :--- |
| **Plugged In** | Is the charging cable connected? |
| **Charging** | Is the car currently charging? |
| **Quick Charging** | Is the car fast-charging (Chademo)? |
| **Charge Complete** | Did charging finish successfully? |
| **A/C Active** | Is the Climate Control running? |
| **Eco Mode** | Is the car in Eco drive mode? |
| **Car Running** | Is the ignition/motor on? |

### Buttons
Press these to send remote commands to your car.

| Button Name | Action |
| :--- | :--- |
| **Refresh Data** | Asks the car to report its status now |
| **Start Charging** | Begins charging immediately (if plugged in) |
| **Start A/C** | Turns on Climate Control |
| **Stop A/C** | Turns off Climate Control |
| **Read TCU Configuration** | Fetches TCU configuration from the car |

### Device Tracker
Shows the car's location on the map.
- **Attributes**: Click the entity for details like `VIN`, `Sim ID`, `Navi ID`, `Firmware Versions`, and `Last Connection` times.

## License

MIT License - See LICENSE file for details
