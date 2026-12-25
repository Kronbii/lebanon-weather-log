"""Write the reports of one day from the data in this repo: python3 report.py 2026-12-25

Each log gets reports/<day>/<log>.md and .svg. Prints them as JSON, for the job that opens a pull request for each.
"""
import csv, datetime as dt, json, re, statistics, sys
from pathlib import Path

from air import CITIES
from chart import chart
from sea import STATIONS as GAUGES

AIRPORTS = {"OLBA": "Beirut", "LCLK": "Larnaca", "LCPH": "Paphos", "LCRA": "Akrotiri", "OSDI": "Damascus"}
WHO = {"pm2_5": 15, "pm10": 45, "no2": 25}  # 24-hour guidelines of 2021, micrograms per cubic metre
SEEN = {"thunderstorm": r"(\+|-|VC)?TS", "fog": r"(FZ)?FG\b", "sand or dust": r"(\+|-|BL|DR)?(DU|SA|DS|SS)\b", "rain": r"(\+|-|VC)?(SH)?(RA|DZ)", "snow": r"(\+|-)?(SH)?SN"}


def read(folder, day):
    """The rows of one day, or of any other start of the time, from the files of its month."""
    return [r for path in sorted(folder.glob(f"{day[:7]}*.csv")) for r in csv.DictReader(path.read_text().splitlines()) if r["time_utc"].startswith(day)]


def weather_seen(raw):
    """What a report says about storms, fog, dust and rain now (not in its trend or remarks)."""
    now = re.split(r" (?:NOSIG|BECMG|TEMPO|RMK)\b", raw)[0]
    return [name for name, code in SEEN.items() if re.search(rf"(?<=\s){code}", now)]


def minute(r):
    return int(r["time_utc"][11:13]) * 60 + int(r["time_utc"][14:16])


def numbers(rows, name):
    return [(minute(r), float(r[name].rstrip("+"))) for r in rows if r[name] != ""]


def table(head, rows):
    return "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in (head, ["---"] * len(head), *rows))


def hour(m):
    return f"{m // 60:02}:{m % 60:02}"


def span(values, form="g"):
    return f"{min(values):{form}} to {max(values):{form}}" if values else "-"


def metar(data, day):
    temps, lines, winds = {}, [], []
    for code, name in AIRPORTS.items():
        rows = read(data / "metar" / code, day)
        t = numbers(rows, "temp_c")
        if not t:
            continue
        temps[name] = t
        strongest = max(((float(r["gust_kt"] or r["wind_kt"]), minute(r)) for r in rows if r["wind_kt"]), default=None)
        if strongest:
            winds.append((*strongest, name))
        seen = sorted({s for r in rows for s in weather_seen(r["raw"])})
        lines.append((f"{name} `{code}`", len(rows), span([v for _, v in t]), f"{strongest[0]:g} at {hour(strongest[1])}" if strongest else "-",
                      span([v for _, v in numbers(rows, "qnh_hpa")]), ", ".join(seen) or "-"))
    if not temps:
        return None
    low, high = (pick((v, name) for name, t in temps.items() for _, v in t) for pick in (min, max))
    summary = f"From {low[0]:g} °C in {low[1]} to {high[0]:g} °C in {high[1]}." + (f" The strongest wind was {max(winds)[0]:g} kt in {max(winds)[2]}." if winds else "")
    return summary, table(("Airport", "Readings", "Temperature (°C)", "Strongest wind or gust (kt)", "Pressure (hPa)", "Seen"), lines), chart("Temperature", "°C", temps, gap=180)


def sea(data, day):
    lines, ranges = {}, []
    for code, name in GAUGES.items():
        level = numbers(read(data / "sea" / code, day), "sea_level_m")
        if len(level) >= 12:
            mean = statistics.mean(v for _, v in level)
            lines[name] = [(m, 100 * (v - mean)) for m, v in level]
            high, low = (pick(level, key=lambda p: p[1]) for pick in (max, min))
            ranges.append((100 * (high[1] - low[1]), name, len(level), hour(high[0]), hour(low[0])))
    if not lines:
        return None
    summary = f"The sea moved by {min(ranges)[0]:.0f} cm in {min(ranges)[1]} and {max(ranges)[0]:.0f} cm in {max(ranges)[1]} between its lowest and highest."
    return summary, table(("Gauge", "Range (cm)", "Highest at", "Lowest at", "5-minute values"), [(n, f"{r:.0f}", h, l, f"{c} of 288") for r, n, c, h, l in ranges]), \
        chart("Sea level", "cm above or below the day's mean", lines, gap=30)


def air(data, day):
    lines, rows = {}, []
    for city in CITIES:
        got = read(data / "air" / city, day)
        if got:
            lines[city.title()] = numbers(got, "pm2_5")
            rows.append([city.title()] + [statistics.mean(v for _, v in numbers(got, n)) for n in ("pm2_5", "pm10", "dust", "no2", "o3")])
    if not rows:
        return None
    best, worst = min(rows, key=lambda r: r[1]), max(rows, key=lambda r: r[1])
    over = [r[0] for r in rows if r[1] > WHO["pm2_5"]]
    above = "All five cities were" if len(over) == 5 else f"{' and '.join(filter(None, (', '.join(over[:-1]), over[-1])))} {'was' if len(over) == 1 else 'were'}" if over else "No city was"
    summary = f"The mean PM2.5 went from {best[1]:.0f} µg/m³ in {best[0]} to {worst[1]:.0f} in {worst[0]}. {above} above the WHO's 24-hour guideline of 15. These are model values, not measurements."
    return summary, table(("Mean of the day, µg/m³", "PM2.5", "PM10", "Dust", "NO2", "Ozone"), [[r[0]] + [f"{v:.0f}" for v in r[1:]] for r in rows]), \
        chart("PM2.5, CAMS Europe model", "µg/m³", lines, gap=60, zero=True, limit=("WHO 24-hour guideline", WHO["pm2_5"]))


LOGS = {"weather": ("Weather", metar, "metar"), "sea": ("Sea level", sea, "sea"), "air": ("Air quality", air, "air")}


def main(day, data=Path("data"), out=Path("reports")):
    date = dt.date.fromisoformat(day)
    done = []
    for log, (name, make, source) in LOGS.items():
        made = make(data, day)
        if not made:
            continue
        summary, facts, svg = made
        folder = out / day
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{log}.svg").write_text(svg)
        text = f"# {name}, {date.day} {date:%B %Y}\n\n{summary}\n\n![{name} on {day}]({log}.svg)\n\n{facts}\n\nTimes are UTC. Made by `report.py` from [data/{source}](../../data/{source}).\n"
        (folder / f"{log}.md").write_text(text)
        done.append({"log": log, "title": f"{name} report for {date.day} {date:%B %Y}", "body": f"{summary}\n\n{facts}",
                     "files": [str(folder / f"{log}.{end}") for end in ("md", "svg")]})
    return done


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
