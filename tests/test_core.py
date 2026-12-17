import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from core import Controller, demand, window, schedule, default_schedule, scheduled
from store import allowed, private_ip, validate_group


class WindowTests(unittest.TestCase):
    def test_boundaries(self):
        for temp, expected in [(67, "HEAT"), (68, "IDLE"), (72, "IDLE"),
                               (76, "IDLE"), (77, "COOL")]:
            self.assertEqual(demand(temp, [68, 76]), expected)

    def test_invalid_windows(self):
        for value in ([76, 68], [70, 71], [0, 90], [float("nan"), 80]):
            with self.assertRaises(ValueError):
                window(value)

    def test_schedule(self):
        s = schedule(default_schedule())
        self.assertEqual(scheduled(s, 0, 359), [68, 76])
        self.assertEqual(scheduled(s, 0, 360), [68, 75])
        s[0][1][0] = 0
        with self.assertRaises(ValueError):
            schedule(s)


class ControlTests(unittest.TestCase):
    def test_compressor_lockout(self):
        c = Controller("conventional")
        self.assertEqual(c.step(0, 80, [68, 76])["Y1"], 0)
        self.assertEqual(c.step(300, 80, [68, 76])["Y1"], 1)
        self.assertEqual(c.step(310, 72, [68, 76])["Y1"], 0)
        self.assertEqual(c.step(609, 80, [68, 76])["Y1"], 0)
        self.assertEqual(c.step(610, 80, [68, 76])["Y1"], 1)

    def test_changeover_and_fault(self):
        c = Controller("conventional")
        self.assertEqual(c.step(0, 60, [68, 76])["W1"], 1)
        o = c.step(301, 80, [68, 76])
        self.assertFalse(any(o.values()))
        self.assertEqual(c.step(601, 80, [68, 76])["Y1"], 1)
        self.assertFalse(any(c.step(602, None, [68, 76]).values()))

    def test_heat_pump_valve(self):
        c = Controller("heat_pump")
        o = c.step(300, 60, [68, 76], valve_on_heat=True, aux=True)
        self.assertEqual(o["OB"], 1)
        self.assertEqual(o["Y1"], 0)
        o = c.step(305, 60, [68, 76], valve_on_heat=True, aux=True)
        self.assertEqual(o["Y1"], 1)
        self.assertEqual(o["AUX"], 0)
        self.assertEqual(c.step(1205, 60, [68, 76], True, True)["AUX"], 1)
        self.assertEqual(c.step(1206, 80, [68, 76], True, True)["Y1"], 0)

    def test_staging(self):
        c = Controller("conventional")
        c.step(0, 60, [68, 76], stages=True)
        self.assertEqual(c.step(600, 60, [68, 76], stages=True)["W2"], 1)


class NetworkTests(unittest.TestCase):
    def test_lan_allowlist(self):
        self.assertTrue(allowed("192.168.1.42", ["192.168.1.0/24"]))
        self.assertFalse(allowed("192.168.2.42", ["192.168.1.0/24"]))
        self.assertFalse(allowed("8.8.8.8", ["10.0.0.0/8"]))
        with self.assertRaises(ValueError):
            private_ip("127.0.0.1")


if __name__ == "__main__":
    unittest.main()

