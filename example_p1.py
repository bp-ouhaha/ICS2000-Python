"""Inspect the raw decoded function values exposed by an ICS2000 P1 module.

Set ICS2000_MAC, ICS2000_EMAIL, and ICS2000_PASSWORD in the environment.
Run once by default, or pass --watch [seconds] to poll repeatedly.
"""
import argparse
import os
import time

from ics2000.Core import Hub


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", nargs="?", const=10, type=float, metavar="SECONDS",
                        help="poll repeatedly (default interval: 10 seconds)")
    parser.add_argument("--swap-tariffs", action="store_true",
                        help="reverse the high and low tariff counters")
    args = parser.parse_args()

    hub = Hub(
        os.environ["ICS2000_MAC"],
        os.environ["ICS2000_EMAIL"],
        os.environ["ICS2000_PASSWORD"],
    )
    p1 = next((device for device in hub.devices() if device.name() == "P1 Module"), None)
    if p1 is None:
        print("No P1 Module found. Devices exposed by the hub:")
        for device in hub.devices():
            print(f"  {device.name()} (id={device._id})")
        return 1

    print(f"P1 module id: {p1._id}")
    while True:
        raw = p1.get_raw_readings()
        readings = p1.get_readings(raw, swap_tariffs=args.swap_tariffs)
        print("\n" + time.strftime("%Y-%m-%d %H:%M:%S %Z"))
        for name, value in readings.items():
            unit = "kWh" if name.endswith("_kwh") else "W"
            decimals = 3 if unit == "kWh" else 0
            print(f"  {name}: {value:.{decimals}f} {unit}")
        print("Unmapped raw values:")
        for index, value in enumerate(raw[6:], start=6):
            print(f"  [{index:02d}] {value}")
        if args.watch is None:
            break
        time.sleep(args.watch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
