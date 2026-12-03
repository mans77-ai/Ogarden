import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEB_API_DIR = os.path.join(ROOT_DIR, "web", "api")

for p in (ROOT_DIR, WEB_API_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import api as ogarden_api  # noqa: E402
from log import Log  # noqa: E402
from soil_moisture_sensor import SoilMoistureSensor  # noqa: E402
from valve import Valve  # noqa: E402


class OgardenApiTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.test_log_path = os.path.join(self.tmpdir.name, "test_log.db")
        self.orig_log = ogarden_api.log
        self.orig_sensor = ogarden_api.sensor
        self.orig_valve = ogarden_api.valve

        ogarden_api.log = Log(self.test_log_path)
        ogarden_api.sensor = SoilMoistureSensor(pin=4, dry_when_high=True, debug=False)
        ogarden_api.valve = Valve(relay_pin=17, active_high=False, debug=False)
        ogarden_api._cancel_valve_timer()
        ogarden_api.valve.off()

        self.client = ogarden_api.app.test_client()

    def tearDown(self):
        ogarden_api._cancel_valve_timer()
        ogarden_api.valve.off()
        ogarden_api.log.close()
        ogarden_api.log = self.orig_log
        ogarden_api.sensor = self.orig_sensor
        ogarden_api.valve = self.orig_valve
        self.tmpdir.cleanup()

    def test_root_returns_status_when_build_missing(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Access-Control-Allow-Origin", resp.headers)

    def test_time_endpoint(self):
        resp = self.client.get("/api/time")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIsInstance(data["time"], float)

    def test_sensor_endpoint_dry_and_wet(self):
        resp = self.client.get("/api/sensor")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["pin"], 4)
        self.assertFalse(data["is_dry"])
        self.assertEqual(data["sensor_value"], 100.0)

        ogarden_api.sensor.debug = True
        resp = self.client.get("/api/sensor")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["is_dry"])
        self.assertEqual(data["sensor_value"], 0.0)

    def test_valve_endpoints(self):
        self.assertEqual(self.client.get("/api/valve").get_json(), {"isValveOn": False})
        self.assertEqual(self.client.get("/api/valve/on").get_json(), {"isValveOn": True})
        self.assertEqual(self.client.get("/api/valve/off").get_json(), {"isValveOn": False})
        self.assertEqual(self.client.post("/api/valve/on").get_json(), {"isValveOn": True})
        self.assertEqual(self.client.post("/api/valve/off").get_json(), {"isValveOn": False})

    def test_random_endpoint_validation(self):
        resp = self.client.get("/api/random?round=3")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("random", resp.get_json())

        bad = self.client.get("/api/random?round=abc")
        self.assertEqual(bad.status_code, 400)

    def test_log_endpoint_and_limit_zero(self):
        ogarden_api.log.add({"ave_temperature": 25.0, "water_amount": 1.2})
        ogarden_api.log.add({"ave_temperature": 26.0, "water_amount": 0.0})

        resp = self.client.get("/api/log?limit=1")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.get_json()), 1)

        empty = self.client.get("/api/log?limit=0")
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.get_json(), {})

        bad = self.client.get("/api/log?limit=bad")
        self.assertEqual(bad.status_code, 400)

    def test_weather_endpoint_success_and_error(self):
        fake_forecast = {
            "ave_probability_of_precipitation": 10.0,
            "total_precipitation": 0.0,
            "ave_relative_humidity": 55.0,
            "ave_sky_cover": 20.0,
            "ave_temperature": 28.0,
            "ave_wind_speed": 12.0,
            "ave_wind_gust": 18.0,
        }
        with patch.object(ogarden_api.weather, "fetch", return_value=fake_forecast):
            resp = self.client.get("/api/weather")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["forecast"], fake_forecast)

        with patch.object(ogarden_api.weather, "fetch", side_effect=RuntimeError("network down")):
            err = self.client.get("/api/weather")
        self.assertEqual(err.status_code, 502)

    def test_auto_irrigate_dry_run_and_real_run(self):
        fake_forecast = {
            "ave_probability_of_precipitation": 0.0,
            "total_precipitation": 0.0,
            "ave_relative_humidity": 40.0,
            "ave_sky_cover": 10.0,
            "ave_temperature": 30.0,
            "ave_wind_speed": 10.0,
            "ave_wind_gust": 15.0,
        }
        ogarden_api.sensor.debug = True

        with patch.object(ogarden_api.weather, "fetch", return_value=fake_forecast):
            dry = self.client.get("/api/auto?dry_run=1")
        self.assertEqual(dry.status_code, 200)
        dry_data = dry.get_json()
        self.assertTrue(dry_data["dry_run"])
        self.assertTrue(dry_data["should_open_valve"])
        self.assertFalse(dry_data["isValveOn"])
        self.assertEqual(len(ogarden_api.log.tail(10)), 0)

        with patch.object(ogarden_api.weather, "fetch", return_value=fake_forecast):
            real = self.client.post("/api/irrigate")
        self.assertEqual(real.status_code, 200)
        real_data = real.get_json()
        self.assertFalse(real_data["dry_run"])
        self.assertTrue(real_data["should_open_valve"])
        self.assertTrue(real_data["isValveOn"])
        self.assertEqual(len(ogarden_api.log.tail(10)), 1)

        # Mettre le capteur dans l'eau doit fermer immédiatement la vanne en mode auto
        wet = self.client.post("/api/sensor/simulate", json={"is_dry": False})
        self.assertEqual(wet.status_code, 200)
        wet_data = wet.get_json()
        self.assertFalse(wet_data["is_dry"])
        self.assertFalse(wet_data["isValveOn"])

    def test_sensor_simulate_and_validation(self):
        resp = self.client.post("/api/sensor/simulate", json={"is_dry": True})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["is_dry"])
        self.assertTrue(data["simulated"])

        reset = self.client.post("/api/sensor/simulate", json={"is_dry": None})
        self.assertEqual(reset.status_code, 200)
        self.assertFalse(reset.get_json()["is_dry"])

        bad = self.client.post("/api/sensor/simulate", json={"is_dry": "invalid"})
        self.assertEqual(bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
