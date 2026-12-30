"""Regression tests for read-only alarm inventory discovery."""

import json
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from ics2000.Core import Hub
from ics2000.Devices import Alarm, AlarmAccessory


def inventory_record(module, **fields):
    return {"data": json.dumps({"module": module}), **fields}


def discover(*records):
    with ExitStack() as stack:
        stack.enter_context(patch.object(Hub, "loginuser"))
        request = stack.enter_context(patch("ics2000.Core.requests.get"))
        stack.enter_context(patch("ics2000.Core.decrypt", side_effect=lambda payload, _key: payload))
        request.return_value.text = json.dumps(records)
        return Hub("00:11:22:33:44:55", "user@example.invalid", "unused").devices()


class AlarmDiscoveryTest(unittest.TestCase):
    def test_alarm_module_is_identified_by_type(self):
        without_info = {"id": 42, "device": 240, "name": "Système de sécurité"}
        with_info = {**without_info, "id": 43, "name": "Bewaking", "info": [1]}

        devices = discover(inventory_record(without_info), inventory_record(with_info))

        self.assertEqual([device.name() for device in devices], ["Système de sécurité", "Bewaking"])
        self.assertTrue(all(isinstance(device, Alarm) for device in devices))

    def test_accessory_metadata_is_read_from_module_or_outer_record(self):
        motion = {"id": 42, "device": 18, "name": "Motion hallway", "info": [1]}
        metadata = {"group": 240, "hidden": True}

        devices = discover(
            inventory_record({**motion, "smd_info": metadata}, smd_info={"group": 0}),
            inventory_record({**motion, "id": 43}, smd_info=metadata),
            inventory_record({**motion, "id": 44}),
        )

        self.assertTrue(all(isinstance(device, AlarmAccessory) for device in devices))
        self.assertEqual([device.smd_info for device in devices], [metadata, metadata, None])
