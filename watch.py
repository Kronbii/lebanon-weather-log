"""Find what is worth telling in the data of this repo. The job that keeps the logs turns it into issues and discussions.

python3 watch.py events     thunderstorms, fog, sand, strong wind, storms in the Beirut forecast, very bad air, and stations that
                            went silent, as JSON. An issue is opened for each and closed when "over" is true, with "ending" as
                            the last comment.
python3 watch.py briefing   the forecast for Beirut, the air and the latest readings, as JSON with a title and a text.
"""
import csv, datetime as dt, json, re, statistics, sys
from pathlib import Path

from report import AIRPORTS, GAUGES, WHO, numbers, read, weather_seen
from air import CITIES

HOUR = dt.timedelta(hours=1)
SILENT = {"metar": 4, "sea": 3}  # hours without a reading; normal gaps are under 2
WIND, GUST = 28, 35  # knots
KINDS = {"thunderstorm": "Thunderstorm", "fog": "Fog", "sand or dust": "Sand or dust in the air", "wind": "Strong wind"}


def when(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def nice(text):
    return text.replace("T", " ").replace("Z", " UTC")


def days(now, back=3):
    return [f"{now - dt.timedelta(days=i):%Y-%m-%d}" for i in range(back, -1, -1)]


def silent(rows, log, code, name, now):
    """A gap that is open now, or closed in these rows."""
    times = [r["time_utc"] for r in rows]
    limit = SILENT[log] * HOUR
    what = "airport has sent no weather report" if log == "metar" else "tide gauge has sent no reading"
    for last, then in zip(times, [*times[1:], None]):
        gap = (when(then) if then else now) - when(last)
        if gap > limit:
            yield {"key": f"silent-{code}-{last}", "title": f"{name} {what} since {nice(last)} (`{code}`)",
                   "body": f"The last one is from {nice(last)}. Usually there is at least one every {2 if log == 'metar' else 1} hours. The log keeps asking, and adds late ones if the source still has them.",
                   "over": bool(then), "ending": f"It is back: the next one is from {nice(then)}, after {gap / HOUR:.0f} hours." if then else ""}


def weather(reports, now):
    """One event per kind and day, for all airports together."""
    found = {}
    for name, r in reports:
        kinds = [k for k in weather_seen(r["raw"]) if k in KINDS]
        if float(r["wind_kt"] or 0) >= WIND or float(r["gust_kt"] or 0) >= GUST:
            kinds.append("wind")
        for kind in kinds:
            found.setdefault((kind, r["time_utc"][:10]), []).append((r["time_utc"], name, r["raw"]))
    for (kind, day), hits in found.items():
        hits.sort()
        places = " and ".join(sorted({h[1] for h in hits}))
        lines = "\n".join(f"- {t[11:16]} UTC, {name}: `{raw}`" for t, name, raw in hits)
        yield {"key": f"{kind.split()[0]}-{day}", "title": f"{KINDS[kind]} in {places}, {day}", "body": f"Reported so far:\n\n{lines}",
               "over": now > when(f"{day}T00:00Z") + 26 * HOUR, "ending": f"The day is over. All reports, from {places}:\n\n{lines}"}


def forecast(tafs, now):
    for r in tafs:
        raw = r["raw"]
        gusts = [int(x) for x in re.findall(r"\d{2}G(\d{2})KT", raw)]
        signs = [text for text, yes in (("thunderstorms", re.search(r"\s(\+|-|VC)?TS", raw)), (f"gusts of {max(gusts, default=0)} kt", max(gusts, default=0) >= GUST),
                                        ("fog", re.search(r"\s(FZ)?FG\b", raw))) if yes]
        if signs:
            yield {"key": f"forecast-{r['valid_from_utc'][:10]}", "title": f"Beirut airport expects {' and '.join(signs)}, forecast of {nice(r['issued_utc'])}",
                   "body": f"Valid from {nice(r['valid_from_utc'])} to {nice(r['valid_to_utc'])}:\n\n```\n{raw}\n```\n\nNot for flight planning.",
                   "over": now > when(r["valid_to_utc"]), "ending": "The forecast has ended. Beirut shares no readings, so whether it came true can only be guessed from Larnaca and Damascus."}


def bad_air(data, now):
    for day in days(now):
        means = {city: statistics.mean(v for _, v in numbers(rows, "pm10")) for city in CITIES if (rows := read(data / "air" / city, day))}
        bad = {c: m for c, m in means.items() if m >= 2 * WHO["pm10"]}
        if bad:
            lines = "\n".join(f"- {c.title()}: {m:.0f} µg/m³" for c, m in bad.items())
            yield {"key": f"air-{day}", "title": f"Very dusty or polluted air in {', '.join(c.title() for c in bad)}, {day}", "body": f"Mean PM10 of the day, in the CAMS Europe model. The WHO's 24-hour guideline is {WHO['pm10']}.\n\n{lines}",
                   "over": now > when(f"{day}T00:00Z") + 26 * HOUR, "ending": "The day is over."}


def events(now, data=Path("data")):
    out, reports = [], []
    for code, name in AIRPORTS.items():
        rows = [r for d in days(now, 14) for r in read(data / "metar" / code, d)]
        reports += [(name, r) for r in rows if now - when(r["time_utc"]) < 72 * HOUR]
        out += silent(rows, "metar", code, name, now)
    for code, name in GAUGES.items():
        out += silent([r for d in days(now, 14) for r in read(data / "sea" / code, d)], "sea", code, name, now)
    return [*out, *weather(reports, now), *forecast(latest_forecasts(data, now), now), *bad_air(data, now)]


def latest_forecasts(data, now):
    rows = [r for p in sorted((data / "taf" / "OLBA").glob("*.csv"))[-2:] for r in csv.DictReader(p.read_text().splitlines())]
    return [r for r in rows if when(r["valid_to_utc"]) > now - 24 * HOUR]


def briefing(now, data=Path("data")):
    parts, today = [], f"{now:%Y-%m-%d}"
    tafs = [r for r in latest_forecasts(data, now) if when(r["valid_to_utc"]) > now]
    if tafs:
        raw = tafs[-1]["raw"]
        temps = [f"{'highest' if k == 'TX' else 'lowest'} {'-' if m else ''}{int(v)} °C around {h}:00 UTC" for k, m, v, h in re.findall(r"(TX|TN)(M?)(\d\d)/\d\d(\d\d)Z", raw)]
        parts.append(f"**Beirut airport's forecast.** {('Temperature: ' + ', '.join(temps) + '. ') if temps else ''}The full text:\n\n```\n{raw}\n```")
    lines = []
    for code, name in AIRPORTS.items():
        rows = [r for d in days(now, 1) for r in read(data / "metar" / code, d) if r["temp_c"]]
        if rows and now - when(rows[-1]["time_utc"]) < SILENT["metar"] * HOUR:
            r = rows[-1]
            lines.append(f"- {name}: {r['temp_c']} °C, wind {r['wind_kt'] or 0} kt, {r['qnh_hpa']} hPa at {r['time_utc'][11:16]} UTC")
    if lines:
        parts.append("**Now.**\n\n" + "\n".join(lines))
    air = [(c.title(), numbers(rows, "pm2_5")) for c in CITIES if (rows := read(data / "air" / c, today))]
    if air:
        parts.append("**Air today** (CAMS Europe model, PM2.5 in µg/m³; the WHO's 24-hour guideline is 15).\n\n" + "\n".join(
            f"- {c}: mean {statistics.mean(v for _, v in p):.0f}, worst {max(v for _, v in p):.0f} at {max(p, key=lambda x: x[1])[0] // 60:02}:00 UTC" for c, p in air))
    return {"title": f"Briefing for {now.day} {now:%B %Y}", "body": "\n\n".join(parts)}


if __name__ == "__main__":
    now = dt.datetime.now(dt.timezone.utc)
    print(json.dumps(events(now) if sys.argv[1] == "events" else briefing(now)))
