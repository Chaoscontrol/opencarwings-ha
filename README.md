# OpenCARWINGS Home Assistant Integration

A Home Assistant integration for OpenCARWINGS that provides real-time data from your Nissan LEAF or other supported electric vehicles.

## Features

- **Real-time vehicle data**: Battery level, range, charging status, and more
- **Multiple vehicle support**: Handles multiple cars in your account with VIN-based differentiation
- **Automatic updates**: Polls data every 5 minutes (configurable)
- **Manual controls**: Button controls for charging, A/C, and data refresh
- **Comprehensive error handling**: Robust API communication with proper logging
- **Device grouping**: All entities properly grouped under individual car devices

## Installation

### HACS (Recommended)

1. Install HACS if you haven't already
2. Add `https://github.com/Chaoscontrol/opencarwings-ha` as a custom repository in HACS
3. Install the "OpenCARWINGS" integration
4. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/opencarwings` directory to your Home Assistant `custom_components` directory
2. Restart Home Assistant

## Configuration

1. Go to **Settings** > **Devices & Services**
2. Click **Add Integration** and search for "OpenCARWINGS"
3. Enter your OpenCARWINGS API key (available from your account settings)
4. Optionally change the server URL (default: `https://opencarwings.viaaq.eu`)
5. Click **Submit**

## Complete Entity Reference

For each vehicle in your account, the following entities will be created (depending on available data). Entity names follow the format `carname_entityname` with VIN included only in the entity_id for clear differentiation.

| Entity Type        | Entity Name              | Description                             | Device Class    | Unit |
| ------------------ | ------------------------ | --------------------------------------- | --------------- | ---- |
| **Sensor**         | Battery Level            | Current battery percentage              | battery         | %    |
| **Sensor**         | Battery Level (Display)  | Battery level as displayed by car       | battery         | %    |
| **Sensor**         | Range (A/C On)           | Estimated range with A/C on             | distance        | km   |
| **Sensor**         | Range (A/C Off)          | Estimated range with A/C off            | distance        | km   |
| **Sensor**         | Battery Level (Bars)     | Battery level displayed as bars         | none            | bars |
| **Sensor**         | Battery Content          | Battery energy content                  | energy          | Wh   |
| **Sensor**         | Capacity Bars            | Battery capacity bars                   | none            | bars |
| **Sensor**         | GIDs                     | Energy capacity measurement unit        | none            | GID  |
| **Sensor**         | Max GIDs                 | Maximum GIDs value                      | none            | GID  |
| **Sensor**         | Battery Health           | Battery health percentage (SOH)         | battery         | %    |
| **Sensor**         | Full Charge Time         | Estimated time for full charge          | duration        | min  |
| **Sensor**         | Limit Charge Time        | Limited charge time                     | duration        | min  |
| **Sensor**         | Odometer                 | Total distance traveled                 | distance        | km   |
| **Sensor**         | Signal Level             | Cellular signal level                   | signal_strength | dBm  |
| **Sensor**         | Gear                     | Current gear position                   | none            | -    |
| **Sensor**         | Counter                  | Vehicle counter value                   | none            | -    |
| **Sensor**         | OBC 6kW                  | On-board charger 6kW status             | none            | -    |
| **Sensor**         | Parameter 21             | System parameter 21                     | none            | -    |
| **Sensor**         | Battery Heater Available | Battery heater availability             | none            | -    |
| **Sensor**         | A/C Status               | Air conditioning system status          | none            | -    |
| **Sensor**         | Eco Mode                 | Eco mode status                         | none            | -    |
| **Sensor**         | Car Running              | Vehicle running status                  | none            | -    |
| **Sensor**         | Location Latitude        | Current latitude coordinate             | none            | °    |
| **Sensor**         | Location Longitude       | Current longitude coordinate            | none            | °    |
| **Sensor**         | At Home                  | Vehicle at home location                | none            | -    |
| **Sensor**         | Last Updated             | Timestamp of last data update           | timestamp       | -    |
| **Sensor**         | EV Info Last Updated     | Timestamp of last EV information update | timestamp       | -    |
| **Sensor**         | Location Last Updated    | Timestamp of last location update       | timestamp       | -    |
| **Sensor**         | Last Connection          | Timestamp of last connection            | timestamp       | -    |
| **Binary Sensor**  | Charging                 | Current charging state                  | power           | -    |
| **Binary Sensor**  | Plugged In               | Whether vehicle is plugged in           | plug            | -    |
| **Binary Sensor**  | Charge Complete          | Charge completion status                | power           | -    |
| **Binary Sensor**  | Quick Charging           | Quick charging status                   | power           | -    |
| **Binary Sensor**  | A/C Active               | Air conditioning active status          | power           | -    |
| **Binary Sensor**  | Eco Mode                 | Eco mode active status                  | power           | -    |
| **Binary Sensor**  | Car Running              | Vehicle running status                  | moving          | -    |
| **Binary Sensor**  | Battery Heater Active    | Battery heater active status            | power           | -    |
| **Binary Sensor**  | OBC 6kW Available        | On-board charger availability           | power           | -    |
| **Binary Sensor**  | At Home Location         | Vehicle at home location                | presence        | -    |
| **Button**         | Refresh Data             | Trigger manual refresh of car data      | none            | -    |
| **Button**         | Start Charging           | Start charging the vehicle              | none            | -    |
| **Button**         | Start A/C                | Start air conditioning                  | none            | -    |
| **Button**         | Stop A/C                 | Stop air conditioning                   | none            | -    |
| **Button**         | Read Configuration       | Read vehicle configuration              | none            | -    |
| **Device Tracker** | Location                 | GPS location tracking                   | location        | -    |

## Controls

### Button Controls

The integration provides convenient button entities for remote control of your vehicle using OpenCARWINGS API commands:

- **Refresh Data**: Manually trigger a data update from OpenCARWINGS (command_type: 1)
- **Start Charging**: Start charging the vehicle remotely (command_type: 2)
- **Start A/C**: Start the air conditioning system (command_type: 3)
- **Stop A/C**: Stop the air conditioning system (command_type: 4)
- **Read Configuration**: Read vehicle configuration data (command_type: 5)

Each button appears as a separate entity under the car device and can be used in automations or activated manually.

### VIN-Based Entity Naming

All entities use VIN-based differentiation to handle multiple vehicles:

- **Entity Name Format**: `{carname}_{entityname}` (clean display names without VIN)
- **Entity ID Format**: `{carname}_{entityname}_{VIN}` (VIN included at end for unique identification)
- **Example**: Entity name `nissan_leaf_battery_level` with ID `nissan_leaf_battery_level_1N4AL3BG5DC123456`

This ensures clean display names while maintaining unique identification for multiple vehicles.

## Troubleshooting

### Common Issues

1. **Authentication errors**: Verify your API key is correct
2. **No data appearing**: Check that your OpenCARWINGS account has vehicles associated
3. **Slow updates**: The integration respects OpenCARWINGS' 5-minute update limit
4. **Multiple vehicles**: Ensure VIN differentiation is working for multiple cars
5. **Button controls not working**: Verify your account has permission for remote commands

## License

MIT License - See LICENSE file for details
