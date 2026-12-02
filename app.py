"""Application d'arrosage automatique du jardin

Combine :
    * Les prévisions météo de l'API Open-Meteo (configurée par défaut sur Dakar, Sénégal)
    * Le capteur numérique de seuil d'humidité du sol sur GPIO Raspberry Pi (broche DO)

Lorsque le capteur détecte un sol sec sous le seuil et que les prévisions
météo confirment le besoin en eau, un relais unique ouvre l'électrovanne.
"""

import os
from pprint import pprint
from dotenv import dotenv_values

from weather import OpenMeteoWeather
from soil_moisture_sensor import SoilMoistureSensor
import soil
from irrigation_model import IrrigationModel
from valve import Valve
from log import Log


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on", "oui")


def load_config(env_path=None):
    """Charge la configuration .env avec des valeurs par défaut pour Dakar et RPi 3."""
    path = env_path or os.path.join(PROJECT_DIR, ".env")
    raw = dotenv_values(path)
    return {
        "USER_AGENT": raw.get("USER_AGENT") or "OgardenDakar/1.0",
        "LATITUDE": float(raw.get("LATITUDE") or 14.7167),
        "LONGITUDE": float(raw.get("LONGITUDE") or -17.4677),
        "LOG": raw.get("LOG") or "log.db",
        "SOIL_SENSOR_PIN": int(raw.get("SOIL_SENSOR_PIN") or 4),
        "SOIL_DRY_WHEN_HIGH": parse_bool(raw.get("SOIL_DRY_WHEN_HIGH"), True),
        "RELAY_PIN": int(raw.get("RELAY_PIN") or 17),
        "RELAY_ACTIVE_HIGH": parse_bool(raw.get("RELAY_ACTIVE_HIGH"), False),
    }


def build_components(config=None):
    """Instancie météo, capteur, modèle d'irrigation, relais unique et journal."""
    cfg = config or load_config()
    weather = OpenMeteoWeather(
        latitude=cfg["LATITUDE"],
        longitude=cfg["LONGITUDE"],
        user_agent=cfg["USER_AGENT"],
    )
    sensor = SoilMoistureSensor(
        pin=cfg["SOIL_SENSOR_PIN"],
        dry_when_high=cfg["SOIL_DRY_WHEN_HIGH"],
    )
    irrigation = IrrigationModel(
        us_gallons=40.3,
        seconds=60 * 60,
        area_square_feet=70,
    )
    valve = Valve(
        relay_pin=cfg["RELAY_PIN"],
        active_high=cfg["RELAY_ACTIVE_HIGH"],
    )
    log_path = cfg["LOG"]
    if not os.path.isabs(log_path):
        log_path = os.path.join(PROJECT_DIR, log_path)
    log = Log(log_path)
    return weather, sensor, irrigation, valve, log


def evaluate_irrigation(weather, sensor, irrigation):
    """Lit la météo API + le seuil GPIO et calcule la durée d'arrosage."""
    weather_data = weather.fetch()
    sensor_data = sensor.measure()
    conditions = {**weather_data, **sensor_data}

    if not sensor.is_dry:
        water = 0.0
        duration = 0.0
    else:
        water = soil.calculate(**conditions)
        duration = irrigation.millimeters_to_seconds(water) if water > 0 else 0.0

    should_open = bool(sensor.is_dry and duration > 0)
    return {
        **conditions,
        "is_dry": sensor.is_dry,
        "water_amount": water,
        "valve_duration": duration,
        "should_open_valve": should_open,
    }


def main():
    weather, sensor, irrigation, valve, log = build_components()
    results = evaluate_irrigation(weather, sensor, irrigation)

    if results["should_open_valve"]:
        valve.timer(results["valve_duration"])
    else:
        valve.off()

    pprint(results)
    log.add(dict(results))
    return results


if __name__ == "__main__":
    main()
