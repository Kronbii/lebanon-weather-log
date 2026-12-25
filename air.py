"""Add the air quality of five Lebanese cities to data/air/, once for each new run of the CAMS Europe model.

These are model values, not measurements: Sensor.Community had no active sensor in Lebanon in December 2026. The model
runs once a day, so there is one update a day with that day's 24 hours. Source: Copernicus (CAMS), through Open-Meteo.
"""
import datetime as dt, sys
from pathlib import Path

from log import add, fetch

API = "https://air-quality-api.open-meteo.com"
CITIES = {"beirut": (33.89, 35.50), "tripoli": (34.43, 35.84), "saida": (33.56, 35.37), "zahle": (33.85, 35.90), "baalbek": (34.01, 36.21)}
VALUES = {"pm2_5": "pm2_5", "pm10": "pm10", "dust": "dust", "nitrogen_dioxide": "no2", "ozone": "o3"}
FIELDS = ["time_utc", *VALUES.values(), "model_run_utc"]  # micrograms per cubic metre


def rows(hourly, day, run):
    return [{"time_utc": t + "Z", **{short: hourly[name][i] for name, short in VALUES.items()}, "model_run_utc": run}
            for i, t in enumerate(hourly["time"]) if t.startswith(day)]


def main(root=Path("data/air")):
    meta = fetch(f"{API}/data/cams_europe/static/meta.json")
    start = dt.datetime.fromtimestamp(meta["last_run_initialisation_time"], dt.timezone.utc)
    day, run = f"{start:%Y-%m-%d}", f"{start:%Y-%m-%dT%H:%MZ}"
    lat, lon = (",".join(str(c[i]) for c in CITIES.values()) for i in (0, 1))
    got = fetch(f"{API}/v1/air-quality?latitude={lat}&longitude={lon}&hourly={','.join(VALUES)}&start_date={day}&end_date={day}"
                "&timezone=UTC&domains=cams_europe")
    new = []
    for city, place in zip(CITIES, got, strict=True):
        found = rows(place["hourly"], day, run)
        if len(found) != 24 or any(v is None for r in found for v in r.values()):
            sys.exit(f"{city}: the model run of {run} is not complete yet")
        new += add(root / city, found, FIELDS, same=("time_utc",))
    if new:
        print(f"Air quality in {len(CITIES)} cities for {day}")


if __name__ == "__main__":
    main()
