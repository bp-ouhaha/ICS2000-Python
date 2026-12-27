"""Inspect the ICS2000 alarm/security module's status payload.

Set ICS2000_MAC, ICS2000_EMAIL, and ICS2000_PASSWORD in the environment.
This prints decoded function arrays so the alarm-state index/value can be
identified from a known disarmed/armed state.
"""
import os

from ics2000.Core import Hub

hub = Hub(
    os.environ["ICS2000_MAC"],
    os.environ["ICS2000_EMAIL"],
    os.environ["ICS2000_PASSWORD"],
)

candidates = [
    device for device in hub.devices()
    if any(word in device.name().lower() for word in ("alarm", "security"))
]

if not candidates:
    print("No device named Alarm/Security found. Devices exposed by the hub:")
    candidates = hub.devices()
    for device in candidates:
        print(f"  {device.name()} (id={device._id})")
else:
    for device in candidates:
        print(f"Found candidate: {device.name()} (id={device._id})")

for device in candidates:
    print(f"\n--- {device.name()} (id={device._id}) ---")
    raw = device.get_raw_readings() if hasattr(device, "get_raw_readings") else hub.get_device_check(device._id)
    if hasattr(device, "get_readings"):
        print("decoded readings:", device.get_readings(raw))
    else:
        print("decoded readings unavailable for this device type")
    print("raw function values:", raw)
