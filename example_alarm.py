"""Read and optionally watch the ICS-2000 alarm module's status payload.

Set ICS2000_MAC, ICS2000_EMAIL, and ICS2000_PASSWORD in the environment.
This example only reads alarm status; it never sends arm/disarm commands.
"""

import argparse
import os
import time
from datetime import datetime

from ics2000.Core import Hub

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--watch",
    action="store_true",
    help="poll for status changes until interrupted with Ctrl+C",
)
parser.add_argument(
    "--interval",
    type=float,
    default=10,
    help="seconds between read-only status polls (default: 10)",
)
args = parser.parse_args()
if args.interval <= 0:
    parser.error("--interval must be greater than zero")

hub = Hub(
    os.environ["ICS2000_MAC"],
    os.environ["ICS2000_EMAIL"],
    os.environ["ICS2000_PASSWORD"],
)

candidates = [
    device
    for device in hub.devices()
    if any(word in device.name().lower() for word in ("alarm", "security"))
]

if not candidates:
    print("No device named Alarm/Security found. Devices exposed by the hub:")
    for device in hub.devices():
        print(f"  {device.name()} (id={device._id})")
    raise SystemExit(1)


def read_status(device):
    raw = (
        device.get_raw_readings()
        if hasattr(device, "get_raw_readings")
        else hub.get_device_check(device._id)
    )
    readings = device.get_readings(raw) if hasattr(device, "get_readings") else {}
    return raw, readings


def report(device, raw, readings):
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{timestamp}] {device.name()} (id={device._id})")
    if readings:
        print("  decoded readings:", readings)
    else:
        print("  decoded readings unavailable for this device type")
    print("  raw function values:", raw)


for device in candidates:
    print(f"Found candidate: {device.name()} (id={device._id})")
    if not args.watch:
        raw, readings = read_status(device)
        report(device, raw, readings)
        continue

    print(f"Watching read-only status every {args.interval:g}s; press Ctrl+C to stop.")
    previous_raw = None
    try:
        while True:
            raw, readings = read_status(device)
            current_raw = tuple(raw)
            if current_raw != previous_raw:
                report(device, raw, readings)
                previous_raw = current_raw
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped. No alarm commands were sent.")
