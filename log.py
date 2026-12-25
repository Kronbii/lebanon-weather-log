"""Add the newest airport weather reports around Lebanon to the CSV files in data/.

Each run asks for the last 36 hours and adds only what is missing, so a late or skipped run loses nothing.
Python standard library only. Source: aviationweather.gov (US National Weather Service).
"""
import csv, datetime as dt, json, sys, urllib.request
from pathlib import Path

API = "https://aviationweather.gov/api/data"
# Beirut (OLBA) has not shared its readings internationally since 26 March 2026. It stays in the list in case they return.
METAR_STATIONS = ["OLBA", "LCLK", "LCPH", "LCRA", "OSDI"]
TAF_STATIONS = ["OLBA"]
METAR_FIELDS = ["time_utc", "type", "temp_c", "dewpoint_c", "wind_dir_deg", "wind_kt", "gust_kt", "visibility_mi", "qnh_hpa", "raw"]
TAF_FIELDS = ["issued_utc", "valid_from_utc", "valid_to_utc", "raw"]


def utc(seconds):
    return dt.datetime.fromtimestamp(int(seconds), dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def metar_row(r):
    return {"time_utc": utc(r["obsTime"]), "type": r.get("metarType"), "temp_c": r.get("temp"), "dewpoint_c": r.get("dewp"),
            "wind_dir_deg": r.get("wdir"), "wind_kt": r.get("wspd"), "gust_kt": r.get("wgst"),
            "visibility_mi": r.get("visib"), "qnh_hpa": r.get("altim"), "raw": " ".join(r["rawOb"].split())}


def taf_row(r):
    issued = dt.datetime.fromisoformat(r["issueTime"].replace("Z", "+00:00"))
    return {"issued_utc": issued.strftime("%Y-%m-%dT%H:%MZ"), "valid_from_utc": utc(r["validTimeFrom"]),
            "valid_to_utc": utc(r["validTimeTo"]), "raw": " ".join(r["rawTAF"].split())}


def add(folder, rows, fields):
    """Add the rows that are not in the monthly files yet; returns the times of the new ones."""
    new, months = [], {}
    for row in rows:
        months.setdefault(row[fields[0]][:7], []).append({k: "" if v is None else str(v) for k, v in row.items()})
    for month, items in months.items():
        path = folder / f"{month}.csv"
        have = list(csv.DictReader(path.open(newline=""))) if path.exists() else []
        seen = {(r[fields[0]], r["raw"]) for r in have}
        fresh = [r for r in {(r[fields[0]], r["raw"]): r for r in items}.values() if (r[fields[0]], r["raw"]) not in seen]
        if fresh:
            folder.mkdir(parents=True, exist_ok=True)
            with path.open("w", newline="") as f:
                w = csv.DictWriter(f, fields, lineterminator="\n")
                w.writeheader()
                w.writerows(sorted(have + fresh, key=lambda r: (r[fields[0]], r["raw"])))
            new += [r[fields[0]] for r in fresh]
    return new


def fetch(kind, stations, extra=""):
    req = urllib.request.Request(f"{API}/{kind}?ids={','.join(stations)}&format=json{extra}", headers={"User-Agent": "lebanon-weather-log"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    return json.loads(body) if body.strip() else []


def main(root=Path("data")):
    metars, tafs = fetch("metar", METAR_STATIONS, "&hours=36"), fetch("taf", TAF_STATIONS)
    if not metars:
        sys.exit("the source returned no reports")
    readings, forecasts = [], []
    for s in METAR_STATIONS:
        readings += add(root / "metar" / s, [metar_row(r) for r in metars if r["icaoId"] == s], METAR_FIELDS)
    for s in TAF_STATIONS:
        forecasts += add(root / "taf" / s, [taf_row(r) for r in tafs if r["icaoId"] == s], TAF_FIELDS)
    parts = [f"{len(x)} new {name}{'s' if len(x) > 1 else ''}" for x, name in ((readings, "reading"), (forecasts, "Beirut forecast")) if x]
    if parts:
        print(f"{' and '.join(parts)}, up to {max(readings + forecasts).replace('T', ' ').replace('Z', ' UTC')}")


if __name__ == "__main__":
    main()
