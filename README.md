# Lebanon weather log

Weather, sea level and air quality around Lebanon, saved by GitHub Actions as they come out. The public feeds are made
for the latest values; this repo keeps them all, so weather model runs such as
[wrf-lebanon-pilot](https://github.com/Kronbii/wrf-lebanon-pilot) can be checked against what was measured.

| Folder | What | Stations |
|---|---|---|
| `data/metar/` | readings (METAR): temperature, dew point, wind, visibility, pressure | Larnaca `LCLK`, Paphos `LCPH`, Akrotiri `LCRA`, Damascus `OSDI` |
| `data/taf/` | official airport forecasts (TAF) | Beirut `OLBA` |
| `data/sea/` | sea level in metres, median of each 5 minutes | Larnaca `larn3`, Paralimni `para1`, Limassol `leme`, Paphos `pafo` |
| `data/air/` | PM2.5, PM10, dust, NO2 and ozone in µg/m³, hourly **model values** | Beirut, Tripoli, Saida, Zahle, Baalbek |

There is one CSV per station and month, and one per day for sea level. Times are UTC. Weather and sea level are updated
about every half hour, air quality once a day.

- **`reports/`** has a page with a chart for each log and finished day. Each comes in as a pull request.
- **Issues** are opened for thunderstorms, fog, sand and strong wind at the airports, storms in the Beirut forecast, very bad
  air, and stations that go silent, and closed when they are over.
- **Discussions** has a short briefing every morning.

All of it is written by the scripts here and in [my profile repo](https://github.com/Kronbii/Kronbii/tree/main/autopilot),
without anybody checking it.

**Beirut has no readings here.** The airport has not shared its METARs internationally since 26 March 2026, only its
forecasts. The script still asks for them, so they will appear under `data/metar/OLBA/` if they return.

**The sea level is from Cyprus.** Lebanon's one gauge, in Batroun, was stuck at the same value on 25 December 2026. Each
gauge has its own zero, so compare changes, not levels. The readings have had no quality control.

**The air quality is not measured.** The one open sensor network I checked, Sensor.Community, had no active sensor in
Lebanon in December 2026, so these are the values of the CAMS Europe model, which has a grid of about 10 km.

Each run also adds what earlier runs missed. To run one yourself: `python3 log.py`, `sea.py` or `air.py` (no packages
needed).

## Sources

- Airport reports: [aviationweather.gov](https://aviationweather.gov/data/api/), US National Weather Service. Not for flight
  planning.
- Sea level: Flanders Marine Institute (VLIZ); Intergovernmental Oceanographic Commission (IOC): Sea level station
  monitoring facility, <https://www.ioc-sealevelmonitoring.org>, DOI [10.14284/482](https://doi.org/10.14284/482).
- Air quality: contains Copernicus Atmosphere Monitoring Service information, through [Open-Meteo](https://open-meteo.com)
  (CC BY 4.0).

Built by Rami Kronbi, engineer in Beirut — [ramikronbi.com](https://ramikronbi.com)
