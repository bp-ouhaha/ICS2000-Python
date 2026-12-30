from typing import Optional


class Device:

    def __init__(self, name, entity_id, hb):
        self._hub = hb
        self._name = name
        self._id = entity_id
        print(str(self._name) + " : " + str(self._id))

    def name(self):
        return self._name

    def turnoff(self):
        cmd = self._hub.getcmdswitch(self._id, False)
        self._hub.sendcommand(cmd.getcommand())

    def turnon(self):
        cmd = self._hub.getcmdswitch(self._id, True)
        self._hub.sendcommand(cmd.getcommand())

    def getstatus(self) -> Optional[bool]:
        return self._hub.getlampstatus(self._id)


class P1(Device):
    """KlikAanKlikUit P1 meter with named electricity readings.

    Cumulative meter counters are returned in kWh; live power is in watts.
    Raw function values remain available for fields not yet mapped.
    """

    _READING_FIELDS = {
        0: ("consumed_low_tariff_kwh", 1000),
        1: ("consumed_high_tariff_kwh", 1000),
        2: ("produced_low_tariff_kwh", 1000),
        3: ("produced_high_tariff_kwh", 1000),
        4: ("power_consumption_w", 1),
        5: ("power_production_w", 1),
    }
    _SWAPPED_TARIFF_INDICES = {0: 1, 1: 0, 2: 3, 3: 2}

    def get_raw_readings(self) -> list:
        """Return the complete decoded function array from the hub."""
        return self._hub.get_device_check(self._id)

    def get_readings(self, raw_values=None, *, swap_tariffs=False) -> dict:
        """Return mapped readings, optionally reversing the app's tariff mapping.

        Pass an existing raw snapshot to avoid making a second hub request.
        """
        raw = self.get_raw_readings() if raw_values is None else raw_values
        readings = {}
        for index, (name, divisor) in self._READING_FIELDS.items():
            if swap_tariffs:
                index = self._SWAPPED_TARIFF_INDICES.get(index, index)
            if index < len(raw):
                readings[name] = raw[index] / divisor
        return readings


class Alarm(Device):
    """Read-only view of the ICS2000 Alarm Module's observed state."""

    def turnoff(self):
        raise NotImplementedError("Alarm control is intentionally read-only")

    def turnon(self):
        raise NotImplementedError("Alarm control is intentionally read-only")

    def getstatus(self):
        return self.get_raw_readings()

    _STATES = {
        1: "disarmed",
        2: "arming_sensor_check",
        3: "walkout_time",
        4: "armed",
        5: "arm_error",
        6: "alarm_triggered",
    }
    _LIVE_OBSERVED_CODES = {1, 2, 3, 4}

    def get_raw_readings(self) -> list:
        """Return the complete decoded function array from the hub."""
        return self._hub.get_device_check(self._id)

    def get_readings(self, raw_values=None) -> dict:
        """Return the observed state code and its known interpretation."""
        raw = self.get_raw_readings() if raw_values is None else raw_values
        if not raw:
            return {}
        code = raw[0] if type(raw[0]) is int else None
        return {
            "state_code": code,
            "state": self._STATES.get(code, "unknown"),
            "observed_live": code in self._LIVE_OBSERVED_CODES,
        }


class AlarmAccessory(Device):
    """Read-only status for ARC remotes, contacts, motion sensors, and sirens."""

    TYPE_NAMES = {
        16: "ARC remote",
        17: "ARC contact sensor",
        18: "ARC motion sensor",
        20: "ARC siren",
    }

    # (slot, true value, false value), based on the 5.1.2 app's models.
    _FIELDS = {
        16: {"battery_low": (1, 0, 1)},
        17: {
            "contact_open": (1, 22, 23),
            "battery_low": (2, 0, 1),
            "connected": (3, 1, 0),
        },
        18: {
            "motion": (1, 22, 0),
            "tamper": (2, 25, 0),
            "battery_low": (3, 0, 1),
            "connected": (4, 1, 0),
        },
        20: {
            "tamper": (4, 25, 0),
            "battery_low": (5, 0, 1),
            "connected": (6, 1, 0),
        },
    }

    def __init__(self, name, entity_id, hb, device_type, smd_info=None):
        super().__init__(name, entity_id, hb)
        self.device_type = device_type
        self.smd_info = smd_info
        self.device_type_name = self.TYPE_NAMES.get(device_type, "unknown alarm accessory")

    def turnoff(self):
        raise NotImplementedError("Alarm accessories are read-only")

    def turnon(self):
        raise NotImplementedError("Alarm accessories are read-only")

    def getstatus(self):
        return self.get_raw_readings()

    def get_raw_readings(self) -> list:
        """Return the unmodified function array from the hub."""
        return self._hub.get_device_check(self._id)

    @staticmethod
    def _read_flag(raw, field):
        index, true_value, false_value = field
        if len(raw) <= index or type(raw[index]) is not int:
            return None
        if raw[index] == true_value:
            return True
        if raw[index] == false_value:
            return False
        return None

    def get_readings(self, raw_values=None) -> dict:
        """Return known status flags, using None for unknown or offline readings."""
        raw = self.get_raw_readings() if raw_values is None else raw_values
        fields = self._FIELDS.get(self.device_type, {})
        readings = {
            "device_type": self.device_type,
            "device_type_name": self.device_type_name,
            "raw_function_values": raw,
        }
        connection = fields.get("connected")
        connected = self._read_flag(raw, connection) if connection is not None else None
        for name, field in fields.items():
            readings[name] = (
                self._read_flag(raw, field)
                if name == "connected" or connection is None or connected is True
                else None
            )
        return readings


class Dimmer(Device):

    def dim(self, level):
        if level < 0 or level > 15:
            return
        cmd = super()._hub.getcmddim(super()._hub, level)
        super()._hub.sendcommand(cmd.getcommand())