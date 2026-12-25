import datetime as dt, sys, tempfile, unittest, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import chart, log, report, watch

NOW = dt.datetime(2026, 12, 25, 18, 0, tzinfo=dt.timezone.utc)


def reading(time, raw="METAR LCLK 251200Z 11006KT 7000 FEW030 22/20 Q1013 NOSIG", **more):
    return {**dict.fromkeys(log.METAR_FIELDS, ""), "time_utc": time, "temp_c": "22", "wind_kt": "6", "raw": raw, **more}


class Reports(unittest.TestCase):
    def test_every_report_has_its_chart(self):
        for page in (ROOT / "reports").glob("*/*.md"):
            with self.subTest(page=str(page.relative_to(ROOT))):
                self.assertIn(f"]({page.stem}.svg)", page.read_text())
                self.assertTrue(ET.parse(page.with_suffix(".svg")).getroot().tag.endswith("svg"))

    def test_report_from_data(self):
        with tempfile.TemporaryDirectory() as d:
            rows = [reading("2026-12-25T11:00Z", temp_c="-3", gust_kt="31"), reading("2026-12-25T12:00Z")]
            log.add(Path(d) / "data/metar/LCLK", rows, log.METAR_FIELDS)
            made = report.main("2026-12-25", Path(d) / "data", Path(d) / "reports")
            self.assertEqual([r["log"] for r in made], ["weather"])
            self.assertIn("From -3 °C in Larnaca to 22 °C in Larnaca. The strongest wind was 31 kt", made[0]["body"])
            self.assertEqual(report.main("2026-12-24", Path(d) / "data", Path(d) / "reports"), [])

    def test_weather_now_without_the_trend(self):
        self.assertEqual(report.weather_seen("METAR LCLK 251200Z 11006KT 3000 +TSRA BKN030 22/20 Q1013 TEMPO FG"), ["thunderstorm"])
        self.assertEqual(report.weather_seen("METAR LCLK 251200Z 11006KT 0300 FG VV001 12/12 Q1013"), ["fog"])
        self.assertEqual(report.weather_seen("METAR LCLK 251200Z 11006KT 8000 BCFG BKN030 22/20 Q1013"), [])

    def test_ticks_cover_the_values(self):
        for low, high in ((0, 5), (-17.2, 18.1), (3, 3), (585, 608)):
            t = chart.ticks(low, high)
            self.assertTrue(t[0] <= low and t[-1] >= high and 2 <= len(t) <= 8, (low, high, t))


class Watch(unittest.TestCase):
    def test_silence_opens_and_closes(self):
        rows = [reading("2026-12-25T10:00Z"), reading("2026-12-25T12:00Z")]
        (one,) = watch.silent(rows, "metar", "LCLK", "Larnaca", NOW)
        self.assertEqual((one["key"], one["over"]), ("silent-LCLK-2026-12-25T12:00Z", False))
        (same,) = watch.silent([*rows, reading("2026-12-25T17:30Z")], "metar", "LCLK", "Larnaca", NOW)
        self.assertEqual((same["key"], same["over"]), (one["key"], True))
        self.assertEqual(list(watch.silent([*rows, reading("2026-12-25T15:30Z")], "metar", "LCLK", "Larnaca", NOW)), [])

    def test_one_event_a_day_for_all_airports(self):
        reports = [("Larnaca", reading("2026-12-25T10:00Z", "METAR X 1Z TSRA")), ("Paphos", reading("2026-12-25T11:00Z", "METAR X 1Z VCTS")), ("Paphos", reading("2026-12-25T12:00Z", gust_kt="40"))]
        got = {e["key"]: e for e in watch.weather(reports, NOW)}
        self.assertEqual(set(got), {"thunderstorm-2026-12-25", "wind-2026-12-25"})
        self.assertIn("Larnaca and Paphos", got["thunderstorm-2026-12-25"]["title"])

    def test_beirut_forecast(self):
        taf = {"issued_utc": "2026-12-25T10:00Z", "valid_from_utc": "2026-12-25T12:00Z", "valid_to_utc": "2026-12-26T12:00Z", "raw": "TAF OLBA 1/2 24020G38KT 8000 NSC TEMPO 1/2 TSRA"}
        (one,) = watch.forecast([taf], NOW)
        self.assertIn("thunderstorms and gusts of 38 kt", one["title"])
        self.assertEqual(list(watch.forecast([{**taf, "raw": "TAF OLBA 1/2 05006KT 8000 NSC BECMG 1/2 24015KT -RA"}], NOW)), [])


if __name__ == "__main__":
    unittest.main()
