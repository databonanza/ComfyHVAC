import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from weather import settings, coordinates, temperature


class WeatherTests(unittest.TestCase):
    def test_zip_preserves_leading_zero(self):
        self.assertEqual(settings({"enabled": True, "zip": "00501"})["zip"], "00501")
        self.assertEqual(settings({"enabled": False, "zip": ""})["zip"], "")

    def test_invalid_settings(self):
        for obj in ({"enabled": True, "zip": ""}, {"enabled": True, "zip": "1234"},
                    {"enabled": True, "zip": "12/45"}, {"enabled": 1, "zip": "12345"}):
            with self.assertRaises(ValueError):
                settings(obj)

    def test_provider_data(self):
        data = {"places": [{"latitude": "41.8", "longitude": "-87.6",
                            "place name": "Chicago", "state abbreviation": "IL"}]}
        self.assertEqual(coordinates(data), (41.8, -87.6, "Chicago", "IL"))
        self.assertEqual(temperature({"current": {"temperature_2m": 31.24}}), 31.2)
        for value in (None, True, float("nan"), 1000):
            with self.assertRaises(ValueError):
                temperature({"current": {"temperature_2m": value}})

    def test_invalid_coordinates(self):
        with self.assertRaises(ValueError):
            coordinates({"places": [{"latitude": "91", "longitude": "0"}]})


if __name__ == "__main__":
    unittest.main()
