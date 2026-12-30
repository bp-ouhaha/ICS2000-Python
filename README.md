# ICS2000 Python

> partially made using GPT-6-luna

A work-in-progress Python client for the KlikAanKlikUit ICS2000 cloud API. Review the code and verify device behavior before relying on it, especially for alarm/security functions.

## Connect to a hub

`Hub` logs in and loads devices when constructed. Keep credentials out of source files; provide them as environment variables:

```sh
export ICS2000_MAC='00:11:22:33:44:55'
export ICS2000_EMAIL='you@example.com'
export ICS2000_PASSWORD='your-password'
```

```python
import os
from ics2000.Core import Hub

hub = Hub(
    os.environ["ICS2000_MAC"],
    os.environ["ICS2000_EMAIL"],
    os.environ["ICS2000_PASSWORD"],
)

for device in hub.devices():
    print(device.name(), device._id)
```

`get_hub(mac, email, password)` is also available and returns a connected `Hub` when the gateway check succeeds.

## Existing hub and device API

The original generic `Device` interface provides `name()`, `turnon()`, `turnoff()`, and `getstatus()`. `Hub` also provides methods such as `get_device_status(entity_id)` and `get_device_check(entity_id)`, which return decoded function-value arrays. The original P1 example used raw indices `[4]` and `[5]` for live consumption and production.

`get_device_status()` and `get_device_check()` are read operations. Hub control methods such as `turnon()`, `turnoff()`, and the Zigbee methods send commands to devices.

## P1 meter

The hub creates a `P1` device for the P1 Module. `P1.get_readings()` returns mapped values with descriptive keys; cumulative counters are converted from Wh to kWh and live power remains in watts:

- `consumed_high_tariff_kwh`
- `consumed_low_tariff_kwh`
- `produced_high_tariff_kwh`
- `produced_low_tariff_kwh`
- `power_consumption_w`
- `power_production_w`

`P1.get_raw_readings()` returns the full decoded function array. The default tariff mapping matches the KlikAanKlikUit app. If your meter reports the tariffs the other way round, use `get_readings(swap_tariffs=True)` or the example's `--swap-tariffs` flag. Pass a previously fetched raw array to `get_readings(raw_values)` to parse it without another hub request. Other indices remain available as raw values.

Run the diagnostic example once or poll every 10 seconds:

```sh
python3 example_p1.py
python3 example_p1.py --watch
python3 example_p1.py --watch 5 --swap-tariffs
```

## Alarm module

The hub creates an `Alarm` device for module type 240 regardless of its name, with name-based discovery as a fallback for older records. `Alarm.get_readings()` reports `state_code` and `state`; `get_raw_readings()` exposes the complete array. Current observations support:

| Code | Interpretation | Evidence |
|---:|---|---|
| 1 | `disarmed` | Observed while disarmed |
| 2 | `arming_sensor_check` | Observed during sensor checking |
| 3 | `walkout_time` | Observed during walkout time |
| 4 | `armed` | Observed while the app reported armed |
| 5 | `arm_error` | Defined in app 5.1.2; not observed live |
| 6 | `alarm_triggered` | Defined in app 5.1.2; not observed live |

`observed_live` distinguishes live observations from app-defined states. Unknown codes return `unknown`. The `Alarm` class is read-only: it does not arm, disarm, or otherwise send alarm commands.

Run the diagnostic example with the same environment variables. It reads the Alarm Module and discovered ARC accessories; `--watch` polls for changes without sending commands:

```sh
python3 example_alarm.py
python3 example_alarm.py --watch --interval 15
```

## Alarm accessories

The gateway inventory exposes ARC accessories as separate records. `Hub` returns these as read-only `AlarmAccessory` objects. `get_readings()` preserves the raw function array and adds these app-defined flags:

| Accessory | Decoded fields |
| --- | --- |
| Remote (16) | `battery_low` |
| Contact (17) | `contact_open`, `battery_low`, `connected` |
| Motion (18) | `motion`, `tamper`, `battery_low`, `connected` |
| Siren (20) | `tamper`, `battery_low`, `connected` |

Unknown values and non-connectivity flags for offline accessories are reported as `None`. Battery status is not a percentage. Older inventory responses may include `smd_info` metadata, which is preserved when present.

## Development notes

Status polling can miss brief events and report delayed offline transitions. Do not rely on alarm or accessory readings for security-critical decisions.
