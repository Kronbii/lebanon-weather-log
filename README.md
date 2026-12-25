# Lebanon weather log

Airport weather reports from around Lebanon, saved every hour by GitHub Actions. The public feed keeps only recent
reports; this repo keeps them all, so weather model runs such as
[wrf-lebanon-pilot](https://github.com/Kronbii/wrf-lebanon-pilot) can be checked against what was measured.

| Folder | What | Stations |
|---|---|---|
| `data/metar/` | readings (METAR): temperature, dew point, wind, visibility, pressure | Larnaca `LCLK`, Paphos `LCPH`, Akrotiri `LCRA`, Damascus `OSDI` |
| `data/taf/` | official airport forecasts (TAF) | Beirut `OLBA` |

There is one CSV per station and month. Times are UTC, and the original report is in the `raw` column.

**Beirut has no readings here.** The airport has not shared its METARs internationally since 26 March 2026, only its
forecasts. The script still asks for them, so they will appear under `data/metar/OLBA/` if they return.

Each run asks for the last 36 hours and adds what is missing. To run it yourself: `python3 log.py` (no packages needed).

Source: [aviationweather.gov](https://aviationweather.gov/data/api/), US National Weather Service. Not for flight planning.
