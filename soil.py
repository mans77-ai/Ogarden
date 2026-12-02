"""Modèle mathématique simple d'humidité du sol

Détermine la quantité d'eau à apporter maintenant en fonction :
    - de l'avancement dans la saison
    - des prévisions météo sur les prochaines heures
    - de la mesure du capteur d'humidité du sol

Retourne :
    - hauteur d'eau uniforme à appliquer (mm)
"""

DEBUG = True

from datetime import datetime

SEASON_START_MONTH_DAY = (5, 11)  # mois et jour de début de saison

# Paramètres du modèle
BASE_WATER_AMOUNT = 2.0   # arrosage de base avant ajustements (mm)
PRECIPITATION_K = 1       # facteur pour les pluies prévues

HUMIDITY_NOMINAL = 50     # humidité nominale sans correction (%)
HUMIDITY_K = 0.1          # facteur d'échelle

SKYCOVER_NOMINAL = 50     # couverture nuageuse nominale (%)
SKYCOVER_K = 0.1          # facteur d'échelle

TEMPERATURE_NOMINAL = 20  # température nominale (°C)
TEMPERATURE_K = 0.4       # facteur d'échelle

WIND_NOMINAL = 7          # vent nominal (km/h)
WIND_K = 0.1              # facteur d'échelle

SENSOR_NOMINAL = 50       # humidité du sol nominale (%)
SENSOR_K = 1.0            # facteur d'échelle

SEASON_K = 0.0016         # facteur saisonnier


def calculate(ave_probability_of_precipitation=0,
              ave_relative_humidity=HUMIDITY_NOMINAL,
              ave_sky_cover=SKYCOVER_NOMINAL,
              ave_temperature=TEMPERATURE_NOMINAL,
              ave_wind_gust=WIND_NOMINAL,
              ave_wind_speed=WIND_NOMINAL,
              total_precipitation=0,
              sensor_value=SENSOR_NOMINAL,
              sensor_min=0,
              sensor_max=100,
              season_start=datetime(datetime.now().year, *SEASON_START_MONTH_DAY)):

    water = BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} montant de base")

    # Réduire l'arrosage si le sol est déjà au-dessus de l'humidité nominale
    water -= (sensor_value - SENSOR_NOMINAL) / SENSOR_NOMINAL * SENSOR_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction capteur d'humidité")

    # Réduire l'arrosage si de la pluie est prévue
    water -= total_precipitation * PRECIPITATION_K
    if DEBUG:
        print(f"{water} après correction précipitations")

    # Réduire l'arrosage si l'air est humide
    water -= (ave_relative_humidity - HUMIDITY_NOMINAL) / HUMIDITY_NOMINAL * HUMIDITY_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction humidité de l'air")

    # Réduire l'arrosage par temps nuageux
    water -= (ave_sky_cover - SKYCOVER_NOMINAL) / SKYCOVER_NOMINAL * SKYCOVER_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction couverture nuageuse")

    # Augmenter l'arrosage par temps chaud
    water += (ave_temperature - TEMPERATURE_NOMINAL) / TEMPERATURE_NOMINAL * TEMPERATURE_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction température")

    # Augmenter l'arrosage par temps venteux
    wind = (ave_wind_speed + ave_wind_gust) / 2
    water += (wind - WIND_NOMINAL) / WIND_NOMINAL * WIND_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction vent")

    # Augmenter l'arrosage au fil de la saison
    water += (datetime.now() - season_start).days * SEASON_K * BASE_WATER_AMOUNT
    if DEBUG:
        print(f"{water} après correction saison")

    # Borner à zéro minimum
    water = 0 if water < 0 else water

    return round(water, 2)


if __name__ == "__main__":
    print(calculate())
