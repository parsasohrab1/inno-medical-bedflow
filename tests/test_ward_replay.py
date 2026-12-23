import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inno_medical_bedflow import ward_replay as replay


class WardReplayTests(unittest.TestCase):
    def test_census_checks_and_missing_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "stays.csv").write_text("start,end\n0,1\n")
            for rows in ("0,5,1\n2,5,0", "0,5,0", "0,0,1", "0,5,NaN"):
                (root / "daily.csv").write_text("day,beds,occupied\n" + rows)
                with self.assertRaises(ValueError):
                    replay.load_ward(root)
            (root / "daily.csv").write_text("day,beds,occupied\n0,5,1\n1,5,0")
            self.assertEqual(replay.load_ward(root)[0], [(5, 1), (5, 0)])

    def test_no_future_information(self):
        completed = dict(ward="unit", admit=1, discharge=4, los=3)
        active = dict(ward="unit", admit=54, discharge=59, los=5)
        future = dict(ward="unit", admit=56, discharge=60, los=4)
        with patch.object(replay.core, "forecast_census") as forecast:
            replay.predict([completed, active, future], 55)
            forecast.assert_called_once_with(
                [completed, dict(ward="unit", admit=54, discharge=56)], "unit", 55)

    def test_capacity_changes_and_matched_baseline(self):
        daily = [(10, 4)] * 56 + [(20, 10)] * 7
        with patch.object(replay, "predict", return_value=[10] * 7):
            report = replay.evaluate(daily, [], 55)
        self.assertEqual(len(report["by_horizon"]), 7)
        for row in report["by_horizon"]:
            self.assertEqual(row["mae"], 0)
            self.assertEqual(row["persistence_mae"], 6)
            self.assertEqual(row["false_positive"], 1)
            self.assertIsNone(row["recall"])

    def test_no_history(self):
        with self.assertRaises(ValueError):
            replay.evaluate([(5, 0)] * 62, [], 55)
        result = replay.evaluate([(5, 0)] * 63, [], 55)
        self.assertEqual(result["origins_unavailable"], 1)
        self.assertIsNone(result["by_horizon"][0]["mae"])
