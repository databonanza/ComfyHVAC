import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
import runtime
from core import Controller
from filtering import TemperatureFilter
from policy import DEFAULTS, validate
from timezone import epoch, local_time
from clock import Clock


class FakeTime:
    ms = 0

    @classmethod
    def ticks_ms(cls):
        return cls.ms

    @staticmethod
    def ticks_diff(a, b):
        return a - b


class Pin:
    on = 0

    def value(self):
        return self.on


class EventSink:
    def observe(self, *args):
        pass

    def recent(self):
        return []


class ClockStub:
    def seconds(self, ms):
        return None


class ProtectionTests(unittest.TestCase):
    def test_policy_validation(self):
        self.assertEqual(validate(DEFAULTS), DEFAULTS)
        for key, value in [("compressor_off", 0), ("offset", 6),
                           ("freeze_enabled", 1), ("timezone", "unknown"),
                           ("stage_delay", 300.5), ("aux_delta", float("nan"))]:
            p = dict(DEFAULTS)
            p[key] = value
            with self.assertRaises(ValueError):
                validate(p)

    def test_minimum_run_and_fault_override(self):
        p = dict(DEFAULTS, heat_min_run=120)
        c = Controller("conventional", p)
        self.assertEqual(c.step(0, 60, [68, 76])["W1"], 1)
        self.assertEqual(c.step(30, 72, [68, 76])["W1"], 1)
        self.assertEqual(c.reason, "minimum run")
        self.assertFalse(any(c.step(31, None, [68, 76]).values()))
        self.assertEqual(c.reason, "sensor fault")

    def test_opposite_demand_overrides_minimum(self):
        c = Controller("conventional", dict(DEFAULTS, heat_min_run=600))
        c.step(0, 60, [68, 76])
        self.assertFalse(any(c.step(1, 80, [68, 76]).values()))
        self.assertEqual(c.reason, "compressor lockout")

    def test_heat_pump_aux_and_valve(self):
        c = Controller("heat_pump")
        c.step(300, 60, [68, 76], True, True)
        self.assertEqual(c.reason, "valve settling")
        self.assertEqual(c.step(305, 60, [68, 76], True, True)["Y1"], 1)
        self.assertEqual(c.step(1204, 60, [68, 76], True, True)["AUX"], 0)
        self.assertEqual(c.step(1205, 60, [68, 76], True, True)["AUX"], 1)
        o = c.step(1206, 80, [68, 76], True, True)
        self.assertEqual(o["AUX"], 0)
        self.assertEqual(o["Y1"], 0)

    def test_filter_recovery_and_calibration(self):
        f = TemperatureFilter(2, 0)
        self.assertIsNone(f.update(68, 0))
        self.assertIsNone(f.update(68, 1))
        self.assertEqual(f.update(100, 2), 70)
        self.assertIsNone(f.current(13))
        self.assertIsNone(f.update(None, 14))
        self.assertIsNone(f.update(68, 15))

    def test_runtime_interlock_and_freeze(self):
        FakeTime.ms = 0
        pin = Pin()
        cfg = {"equipment": "conventional", "armed": True}
        with patch.object(runtime, "time", FakeTime), patch.object(runtime, "Events", EventSink), \
             patch.object(runtime, "load", side_effect=OSError):
            r = runtime.Runtime(cfg, pin, ClockStub())
            for n in range(3):
                FakeTime.ms = n * 1000
                out = r.step(40, 40, [68, 76])
            self.assertFalse(any(out.values()))
            self.assertTrue(r.freeze)
            pin.on = 1
            self.assertEqual(r.step(40, 40, [68, 76])["W1"], 1)
            with self.assertRaises(ValueError):
                r.policy_update(DEFAULTS)
            self.assertFalse(any(r.step(None, None, [68, 76]).values()))
            pin.on = 0
            self.assertFalse(any(r.step(50, 40, [68, 76]).values()))
            self.assertFalse(r.freeze)

    def test_unarmed_even_when_switch_on(self):
        FakeTime.ms = 0
        pin = Pin()
        pin.on = 1
        with patch.object(runtime, "time", FakeTime), patch.object(runtime, "Events", EventSink), \
             patch.object(runtime, "load", side_effect=OSError):
            r = runtime.Runtime({"equipment": "conventional", "armed": False}, pin, ClockStub())
            for n in range(4):
                FakeTime.ms = n * 1000
                self.assertFalse(any(r.step(60, 40, [68, 76]).values()))

    def test_enable_restarts_compressor_lockout(self):
        FakeTime.ms = 0
        pin = Pin()
        with patch.object(runtime, "time", FakeTime), patch.object(runtime, "Events", EventSink), \
             patch.object(runtime, "load", side_effect=OSError):
            r = runtime.Runtime({"equipment": "conventional", "armed": True}, pin, ClockStub())
            for n in (0, 1, 2, 400):
                FakeTime.ms = n * 1000
                r.step(80, 40, [68, 76])
            pin.on = 1
            self.assertEqual(r.step(80, 40, [68, 76])["Y1"], 0)
            for n in range(401, 700):
                FakeTime.ms = n * 1000
                self.assertEqual(r.step(80, 40, [68, 76])["Y1"], 0)
            FakeTime.ms = 700000
            self.assertEqual(r.step(80, 40, [68, 76])["Y1"], 1)


class TimeTests(unittest.TestCase):
    def test_central_dst(self):
        self.assertEqual(local_time(epoch(2026, 3, 8, 7) + 59 * 60, "US/Central")[3:5], (1, 59))
        self.assertEqual(local_time(epoch(2026, 3, 8, 8), "US/Central")[3:5], (3, 0))
        self.assertEqual(local_time(epoch(2026, 11, 1, 7), "US/Central")[3:5], (1, 0))
        self.assertEqual(local_time(epoch(2026, 7, 1, 12), "US/Arizona")[3], 5)

    def test_calendar_validation(self):
        c = Clock(None)
        self.assertEqual(c._seconds([2026, 1, 1, 0, 0, 0]), epoch(2026, 1, 1, 0))
        with self.assertRaises(ValueError):
            c._seconds([2026, 2, 30, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
