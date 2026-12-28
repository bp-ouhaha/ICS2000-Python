"""Read and optionally watch ICS-2000 Alarm module and accessory status.

Set ICS2000_MAC, ICS2000_EMAIL, and ICS2000_PASSWORD in the environment.
This example only reads status; it never sends alarm or accessory commands.
"""

import argparse
import os
import time
from datetime import datetime

from ics2000.Core import Hub
from ics2000.Devices import Alarm, AlarmAccessory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--watch",
    action="store_true",
    help="poll for status changes until interrupted with Ctrl+C",
)
parser.add_argument(
    "--interval",
    type=float,
    default=15,
    help="seconds between read-only status polls (default: 15)",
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
    device for device in hub.devices() if isinstance(device, (Alarm, AlarmAccessory))
]
if not candidates:
    print("No Alarm Module or recognized ARC alarm accessories found.")
    raise SystemExit(1)


def read_status(device):
    raw = device.get_raw_readings()
    return raw, device.get_readings(raw)


def report(device, raw, readings):
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{timestamp}] {device.name()} (id={device._id})")
    if isinstance(device, AlarmAccessory):
        print(f"  type: {device.device_type} ({device.device_type_name})")
        print(f"  smd_info: {device.smd_info}")
    print("  decoded readings:", readings)
    print("  raw function values:", raw)


if not args.watch:
    for device in candidates:
        raw, readings = read_status(device)
        report(device, raw, readings)
else:
    print(
        f"Watching {len(candidates)} read-only Alarm/accessory statuses every "
        f"{args.interval:g}s; press Ctrl+C to stop."
    )
    previous_raw = {}
    try:
        while True:
            for device in candidates:
                raw, readings = read_status(device)
                current_raw = tuple(raw)
                if current_raw != previous_raw.get(device._id):
                    report(device, raw, readings)
                    previous_raw[device._id] = current_raw
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped. No alarm or accessory commands were sent.")
