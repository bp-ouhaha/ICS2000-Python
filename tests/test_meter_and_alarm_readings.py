"""Regression tests for the app-derived P1 and read-only alarm mappings."""

import unittest
from unittest.mock import Mock

from ics2000.Devices import Alarm, AlarmAccessory, P1


class ReadingsTest(unittest.TestCase):
    def test_p1_tariffs_can_be_reversed_without_affecting_live_power(self):
        p1 = P1("P1", 1, Mock())
        raw = [1000, 2000, 3000, 4000, 500, 60]
        default = p1.get_readings(raw)
        swapped = p1.get_readings(raw, swap_tariffs=True)
        self.assertEqual(
            default,
            {
                "consumed_low_tariff_kwh": 1,
                "consumed_high_tariff_kwh": 2,
                "produced_low_tariff_kwh": 3,
                "produced_high_tariff_kwh": 4,
                "power_consumption_w": 500,
                "power_production_w": 60,
            },
        )
        self.assertEqual(
            swapped,
            {
                "consumed_low_tariff_kwh": 2,
                "consumed_high_tariff_kwh": 1,
                "produced_low_tariff_kwh": 4,
                "produced_high_tariff_kwh": 3,
                "power_consumption_w": 500,
                "power_production_w": 60,
            },
        )

    def test_app_defined_alarm_codes_are_not_marked_live_observed(self):
        alarm = Alarm("Alarm", 1, Mock())
        for code, state, observed in (
            (1, "disarmed", True),
            (4, "armed", True),
            (5, "arm_error", False),
            (6, "alarm_triggered", False),
            (99, "unknown", False),
        ):
            with self.subTest(code=code):
                self.assertEqual(
                    alarm.get_readings([code]),
                    {
                        "state_code": code,
                        "state": state,
                        "observed_live": observed,
                    },
                )

    def test_alarm_accessory_flags(self):
        for device_type, raw, expected in (
            (16, [39, 0], {"battery_low": True}),
            (17, [39, 22, 1, 1], {"contact_open": True, "battery_low": False, "connected": True}),
            (17, [39, 23, 0, 1], {"contact_open": False, "battery_low": True, "connected": True}),
            (17, [39, 0, 1, 1], {"contact_open": None}),
            (18, [39, 22, 25, 0, 1], {"motion": True, "tamper": True, "battery_low": True}),
            (
                18,
                [39, 22, 25, 0, 0],
                {"motion": None, "tamper": None, "battery_low": None, "connected": False},
            ),
            (18, [39, 22, 25, 0], {"motion": None, "connected": None}),
            (
                20,
                [39, 0, 0, 0, 25, 1, 1],
                {"tamper": True, "battery_low": False, "connected": True},
            ),
        ):
            with self.subTest(device_type=device_type, raw=raw):
                device = AlarmAccessory("Accessory", 1, Mock(), device_type)
                readings = device.get_readings(raw)
                self.assertEqual(readings["raw_function_values"], raw)
                self.assertEqual({key: readings[key] for key in expected}, expected)

    def test_alarm_and_accessories_reject_commands(self):
        hub = Mock()
        for device in (Alarm("Alarm", 1, hub), AlarmAccessory("Siren", 2, hub, 20)):
            with self.assertRaises(NotImplementedError):
                device.turnon()
            with self.assertRaises(NotImplementedError):
                device.turnoff()
        self.assertEqual(hub.mock_calls, [])
