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
        0: ("consumed_high_tariff_kwh", 1000),
        1: ("consumed_low_tariff_kwh", 1000),
        2: ("produced_high_tariff_kwh", 1000),
        3: ("produced_low_tariff_kwh", 1000),
        4: ("power_consumption_w", 1),
        5: ("power_production_w", 1),
    }

    def get_raw_readings(self) -> list:
        """Return the complete decoded function array from the hub."""
        return self._hub.get_device_check(self._id)

    def get_readings(self, raw_values=None) -> dict:
        """Return mapped values with descriptive keys and documented units.

        Pass an existing raw snapshot to avoid making a second hub request.
        """
        raw = self.get_raw_readings() if raw_values is None else raw_values
        readings = {}
        for index, (name, divisor) in self._READING_FIELDS.items():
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
        5: "alarm_triggered (inferred; not yet observed)",
    }

    def get_raw_readings(self) -> list:
        """Return the complete decoded function array from the hub."""
        return self._hub.get_device_check(self._id)

    def get_readings(self, raw_values=None) -> dict:
        """Return the observed state code and its known interpretation."""
        raw = self.get_raw_readings() if raw_values is None else raw_values
        if not raw:
            return {}
        code = raw[0]
        return {
            "state_code": code,
            "state": self._STATES.get(code, "unknown"),
        }


class AlarmAccessory(Device):
    """Read-only raw status for ARC remotes, contacts, motion sensors, and sirens."""

    TYPE_NAMES = {
        16: "ARC remote",
        17: "ARC contact sensor",
        18: "ARC motion sensor",
        20: "ARC siren",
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
        """Return the unmodified function array; accessory slots are not mapped yet."""
        return self._hub.get_device_check(self._id)

    def get_readings(self, raw_values=None) -> dict:
        raw = self.get_raw_readings() if raw_values is None else raw_values
        return {
            "device_type": self.device_type,
            "device_type_name": self.device_type_name,
            "raw_function_values": raw,
        }


class Dimmer(Device):

    def dim(self, level):
        if level < 0 or level > 15:
            return
        cmd = super()._hub.getcmddim(super()._hub, level)
        super()._hub.sendcommand(cmd.getcommand())