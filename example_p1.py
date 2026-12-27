"""Inspect the raw decoded function values exposed by an ICS2000 P1 module.

Set ICS2000_MAC, ICS2000_EMAIL, and ICS2000_PASSWORD in the environment.
Run once by default, or pass --watch [seconds] to poll repeatedly.
"""
import argparse
import os
import time

from ics2000.Core import Hub


P1_FIELDS = {
    0: ("Power consumed (high tariff)", "kWh", 1000),
    1: ("Power consumed (low tariff)", "kWh", 1000),
    2: ("Power produced (high tariff)", "kWh", 1000),
    3: ("Power produced (low tariff)", "kWh", 1000),
    4: ("Realtime power consumption", "W", 1),
    5: ("Realtime power production", "W", 1),
}



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", nargs="?", const=10, type=float, metavar="SECONDS",
                        help="poll repeatedly (default interval: 10 seconds)")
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
        readings = p1.get_readings(raw)
        print("\n" + time.strftime("%Y-%m-%d %H:%M:%S %Z"))
        for name, value in readings.items():
            unit = "kWh" if name.endswith("_kwh") else "W"
            decimals = 3 if unit == "kWh" else 0
            print(f"  {name}: {value:.{decimals}f} {unit}")
        print("Unmapped raw values:")
        for index, value in enumerate(raw):
            if index not in P1_FIELDS:
                print(f"  [{index:02d}] {value}")
        if args.watch is None:
            break
        time.sleep(args.watch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
