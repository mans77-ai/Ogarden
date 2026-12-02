import requests
from datetime import datetime, timedelta, timezone
from pprint import pprint


class OpenMeteoWeather:
    """Récupère et résume les prévisions météo via l'API Open-Meteo (mondiale).

    Les coordonnées par défaut pointent vers Dakar, Sénégal (14.7167, -17.4677).
    Renvoie les clés attendues par soil.calculate().
    """

    def __init__(
        self,
        latitude=14.7167,
        longitude=-17.4677,
        user_agent="OgardenDakar/1.0",
        forecast_hours=12,
        api_server="https://api.open-meteo.com/v1/forecast",
        debug=False,
    ):
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.forecast_hours = forecast_hours
        self.api_server = api_server
        self.debug = debug
        self.headers = {"User-Agent": user_agent}

    def fetch(self):
        """Récupère les prévisions horaires et les résume sur forecast_hours."""
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "hourly": ",".join(
                [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "precipitation_probability",
                    "precipitation",
                    "cloud_cover",
                    "wind_speed_10m",
                    "wind_gusts_10m",
                ]
            ),
            "timezone": "UTC",
            "forecast_days": 2,
        }

        resp = requests.get(
            self.api_server, params=params, headers=self.headers, timeout=15
        )
        resp.raise_for_status()
        data = resp.json()

        hourly = data["hourly"]
        times = hourly["time"]

        now = datetime.now(timezone.utc)
        end = now + timedelta(hours=self.forecast_hours)

        indices = []
        for idx, t_str in enumerate(times):
            slot_time = datetime.strptime(t_str, "%Y-%m-%dT%H:%M").replace(
                tzinfo=timezone.utc
            )
            if now <= slot_time <= end:
                indices.append(idx)

        def avg(key):
            vals = [hourly[key][i] for i in indices if hourly[key][i] is not None]
            return 0.0 if not vals else round(sum(vals) / len(vals), 2)

        def total(key):
            vals = [hourly[key][i] for i in indices if hourly[key][i] is not None]
            return 0.0 if not vals else round(sum(vals), 2)

        summary = {
            "ave_probability_of_precipitation": avg("precipitation_probability"),
            "total_precipitation": total("precipitation"),
            "ave_relative_humidity": avg("relative_humidity_2m"),
            "ave_sky_cover": avg("cloud_cover"),
            "ave_temperature": avg("temperature_2m"),
            "ave_wind_speed": avg("wind_speed_10m"),
            "ave_wind_gust": avg("wind_gusts_10m"),
        }

        if self.debug:
            pprint(summary)

        return summary


# Alias de rétrocompatibilité
NationalWeatherService = OpenMeteoWeather


if __name__ == "__main__":
    weather = OpenMeteoWeather(debug=True)
    pprint(weather.fetch())
