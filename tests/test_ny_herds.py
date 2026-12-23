import unittest
from bestflow.data.ny_herds import observations, continuous_windows


class NewYorkBeds(unittest.TestCase):
    def test_snapshot_counts(self):
        for year, count, facilities in [(2022, 58025, 199), (2025, 39744, 207)]:
            pfis = set()
            n = 0
            for row in observations(year):
                pfis.add(row["facility"])
                n += 1
            self.assertEqual((n, len(pfis)), (count * 2, facilities))

    def test_calendar_gaps(self):
        windows = list(continuous_windows(2022, "000583", "icu"))
        self.assertGreater(len(windows), 1)
        for window in windows:
            self.assertEqual((window[-1]["date"] - window[0]["date"]).days + 1, len(window))
            self.assertTrue(all(row["beds"] > 0 for row in window))
