"""Add the newest sea level readings from the Cyprus tide gauges across from Lebanon to data/sea/.

The gauges report every minute; this keeps the median of each 5 minutes. Each run asks for the last 12 hours and adds
what is missing. Source: IOC Sea Level Station Monitoring Facility. The readings have had no quality control.
"""
import datetime as dt, statistics, sys
from pathlib import Path

from log import add, fetch

API = "https://www.ioc-sealevelmonitoring.org/service.php"
# Batroun (batr1), the one gauge in Lebanon, is left out: on 25 Dec 2026 it was stuck near -2.35 m and showed no tide.
STATIONS = {"larn3": "Larnaca", "para1": "Paralimni", "leme": "Limassol", "pafo": "Paphos"}
FIELDS = ["time_utc", "sea_level_m", "readings"]


def rows(readings, now):
    """Medians of the 5-minute steps that ended at least 15 minutes ago, so that late readings are in."""
    steps = {}
    for r in readings:
        t = dt.datetime.strptime(r["stime"].strip(), "%Y-%m-%d %H:%M:%S")
        steps.setdefault(t.replace(minute=t.minute - t.minute % 5, second=0), []).append(r["slevel"])
    return [{"time_utc": t.strftime("%Y-%m-%dT%H:%MZ"), "sea_level_m": f"{statistics.median(v):.3f}", "readings": len(v)}
            for t, v in sorted(steps.items()) if t + dt.timedelta(minutes=20) <= now]


def main(root=Path("data/sea")):
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    # Start on a full 5 minutes, or the first step would be cut short.
    start = (now - dt.timedelta(hours=12)).replace(minute=0, second=0)
    new, stations, failed = [], [], []
    for code, name in STATIONS.items():
        try:
            got = fetch(f"{API}?query=data&code={code}&timestart={start:%FT%T}&timestop={now:%FT%T}&format=json")
            times = add(root / code, rows(got, now), FIELDS, same=("time_utc",), per=10)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"{name}: {e}", file=sys.stderr)
            failed.append(name)
            continue
        if times:
            new += times
            stations.append(name)
    if len(failed) == len(STATIONS):
        sys.exit("no gauge could be read")
    if new:
        print(f"Sea level at {', '.join(stations)} up to {max(new).replace('T', ' ').replace('Z', ' UTC')}")


if __name__ == "__main__":
    main()
