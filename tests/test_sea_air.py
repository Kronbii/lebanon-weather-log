import datetime as dt, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import air, log, sea


class Sea(unittest.TestCase):
    READINGS = [{"slevel": v, "stime": f"2026-12-25 10:{m:02}:00"} for m, v in ((0, 0.10), (1, 0.12), (4, 0.90), (5, 0.20), (12, 0.30))]

    def test_median_of_finished_steps(self):
        rows = sea.rows(self.READINGS, dt.datetime(2026, 12, 25, 10, 26))
        self.assertEqual([(r["time_utc"][11:16], r["sea_level_m"], r["readings"]) for r in rows], [("10:00", "0.120", 3), ("10:05", "0.200", 1)])

    def test_one_file_per_day_and_no_repeats(self):
        rows = sea.rows(self.READINGS, dt.datetime(2026, 12, 26))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(log.add(Path(d), rows, sea.FIELDS, same=("time_utc",), per=10)), 3)
            changed = [{**r, "sea_level_m": "9"} for r in rows]
            self.assertEqual(log.add(Path(d), changed, sea.FIELDS, same=("time_utc",), per=10), [])
            self.assertTrue((Path(d) / "2026-12-25.csv").exists())


class Air(unittest.TestCase):
    def test_only_the_day_of_the_run(self):
        hourly = {"time": ["2026-12-24T23:00", "2026-12-25T00:00"], **{name: [1.0, 2.0] for name in air.VALUES}}
        rows = air.rows(hourly, "2026-12-25", "2026-12-25T00:00Z")
        self.assertEqual([(r["time_utc"], r["no2"]) for r in rows], [("2026-12-25T00:00Z", 2.0)])
        self.assertEqual(list(rows[0]), air.FIELDS)


if __name__ == "__main__":
    unittest.main()
