import csv, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import log

METAR = {"icaoId": "LCLK", "obsTime": 1798200000, "metarType": "METAR", "temp": 22, "dewp": 20, "wdir": 110, "wspd": 6,
         "visib": 4.35, "altim": 1013, "rawOb": "METAR LCLK 251200Z 11006KT 7000 FEW030 22/20 Q1013 NOSIG"}
TAF = {"icaoId": "OLBA", "issueTime": "2026-12-25T10:00:00.000Z", "validTimeFrom": 1798200000, "validTimeTo": 1798286400,
       "rawTAF": "TAF OLBA 251000Z 2512/2612 05006KT 8000 NSC \n  BECMG 2518/2521 16010KT"}


class Log(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def rows(self, month):
        return list(csv.DictReader((self.dir / f"{month}.csv").read_text().splitlines()))

    def test_reading_is_decoded(self):
        row = log.metar_row(METAR)
        self.assertEqual((row["time_utc"], row["temp_c"], row["gust_kt"]), ("2026-12-25T12:00Z", 22, None))

    def test_forecast_is_one_line(self):
        row = log.taf_row(TAF)
        self.assertEqual((row["issued_utc"], row["valid_to_utc"]), ("2026-12-25T10:00Z", "2026-12-26T12:00Z"))
        self.assertNotIn("\n", row["raw"])

    def test_second_run_adds_nothing(self):
        rows = [log.metar_row(METAR), log.metar_row(METAR)]
        self.assertEqual(len(log.add(self.dir, rows, log.METAR_FIELDS)), 1)
        self.assertEqual(log.add(self.dir, rows, log.METAR_FIELDS), [])

    def test_late_report_is_sorted_in_and_months_are_split(self):
        log.add(self.dir, [log.metar_row(METAR)], log.METAR_FIELDS)
        early = {**METAR, "obsTime": METAR["obsTime"] - 3600, "rawOb": "METAR LCLK 251100Z"}
        january = {**METAR, "obsTime": METAR["obsTime"] + 10 * 86400}
        log.add(self.dir, [log.metar_row(early), log.metar_row(january)], log.METAR_FIELDS)
        self.assertEqual([r["time_utc"][11:16] for r in self.rows("2026-12")], ["11:00", "12:00"])
        self.assertEqual(len(self.rows("2027-01")), 1)


if __name__ == "__main__":
    unittest.main()
