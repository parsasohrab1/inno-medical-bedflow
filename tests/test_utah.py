import os
import tempfile
import unittest
from datetime import time
from openpyxl import Workbook
from inno_medical_bedflow import utah


class TestUtahIngestion(unittest.TestCase):
    def _workbook(self, rows):
        temp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
        temp.close()
        wb = Workbook()
        ws = wb.active
        ws.append(["RoomAlias", "StudyDay", "start_dt_1", "end_dt_1", "PatID_1",
                   "start_dt_2", "end_dt_2", "PatID_2",
                   "start_dt_3", "end_dt_3", "PatID_3"])
        for row in rows:
            ws.append(row)
        wb.save(temp.name)
        wb.close()
        self.addCleanup(lambda: os.path.exists(temp.name) and os.unlink(temp.name))
        return temp.name

    def test_extracts_occupied_interval_and_skips_empty_room_alias(self):
        path = self._workbook([
            ["R-01", 1, time(8, 0), time(12, 30), "PAT-123UU",
             None, None, None, None, None, None],
            ["R-02", 1, time(0, 0), time(23, 59), "PAT-912UU",
             None, None, None, None, None, None],
        ])
        intervals, report = utah.read_intervals(path)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0]["duration_minutes"], 270)
        self.assertEqual(report["empty_room_intervals_skipped"], 1)
        self.assertFalse(report["capacity_inferred"])
        self.assertFalse(report["ward_mapping_available"])

    def test_literal_null_markers_are_treated_as_blank_slots(self):
        path = self._workbook([
            ["R-01", 1, time(8, 0), time(9, 0), "PAT-123UU",
             "NULL", "NULL", "NULL", "NULL", "NULL", "NULL"],
        ])
        intervals, report = utah.read_intervals(path)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(report["blank_slots_skipped"], 2)
        self.assertEqual(report["invalid_intervals"], [])

    def test_rejects_invalid_or_incomplete_interval(self):
        path = self._workbook([
            ["R-01", 1, time(13, 0), time(12, 0), "PAT-123UU",
             None, None, None, None, None, None],
            ["R-02", 2, time(8, 0), None, "PAT-124UU",
             None, None, None, None, None, None],
        ])
        intervals, report = utah.read_intervals(path)
        self.assertEqual(intervals, [])
        self.assertEqual(len(report["invalid_intervals"]), 2)
        self.assertEqual(report["quality_status"], "review_required")

    def test_daily_metrics_calculate_room_hours_and_peak_concurrency(self):
        intervals = [
            {"study_day": 1, "room_alias": "R1", "duration_minutes": 120,
             "start_minute": 60, "end_minute": 180},
            {"study_day": 1, "room_alias": "R1", "duration_minutes": 60,
             "start_minute": 90, "end_minute": 150},
            {"study_day": 1, "room_alias": "R2", "duration_minutes": 60,
             "start_minute": 120, "end_minute": 180},
            {"study_day": 1, "room_alias": "R1", "duration_minutes": 60,
             "start_minute": 300, "end_minute": 360},
        ]
        metrics = utah.daily_occupancy_metrics(intervals)[0]
        self.assertEqual(metrics["occupied_room_hours"], 4.0)
        self.assertEqual(metrics["rooms_with_occupancy"], 2)
        self.assertEqual(metrics["peak_concurrent_occupied_rooms"], 2)
        self.assertFalse(metrics["capacity_denominator_available"])

    def test_daily_metrics_keep_observed_zero_occupancy_days(self):
        intervals = [
            {"study_day": 1, "room_alias": "R1", "duration_minutes": 60,
             "start_minute": 60, "end_minute": 120},
        ]
        metrics = utah.daily_occupancy_metrics(intervals, study_days=[1, 2, 3])
        self.assertEqual([row["study_day"] for row in metrics], [1, 2, 3])
        zero_day = metrics[1]
        self.assertEqual(zero_day["occupied_intervals"], 0)
        self.assertEqual(zero_day["rooms_with_occupancy"], 0)
        self.assertEqual(zero_day["occupied_room_hours"], 0)
        self.assertEqual(zero_day["mean_concurrent_occupied_rooms"], 0)
        self.assertEqual(zero_day["peak_concurrent_occupied_rooms"], 0)
        self.assertFalse(zero_day["capacity_denominator_available"])

    def test_prepare_includes_source_day_with_only_empty_room_record(self):
        path = self._workbook([
            ["R-01", 1, time(8, 0), time(9, 0), "PAT-123UU",
             None, None, None, None, None, None],
            ["R-02", 2, time(0, 0), time(23, 59), "PAT-912UU",
             None, None, None, None, None, None],
        ])
        with tempfile.TemporaryDirectory() as out:
            report = utah.prepare(path, out)
            import csv
            with open(os.path.join(out, "daily_occupancy_metrics.csv"),
                      newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([int(row["study_day"]) for row in rows], [1, 2])
            self.assertEqual(int(rows[1]["occupied_intervals"]), 0)
            self.assertEqual(float(rows[1]["occupied_room_hours"]), 0)
            self.assertEqual(report["daily_metrics_exported"], 2)

    def test_prepare_writes_csv_and_json_report(self):
        path = self._workbook([
            ["R-01", 3, time(9, 0), time(10, 0), "PAT-123UU",
             None, None, None, None, None, None],
        ])
        with tempfile.TemporaryDirectory() as out:
            report = utah.prepare(path, out)
            self.assertTrue(os.path.exists(os.path.join(out, "room_intervals.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "ingestion_report.json")))
            self.assertTrue(os.path.exists(os.path.join(out, "daily_occupancy_metrics.csv")))
            self.assertEqual(report["intervals_exported"], 1)
            self.assertEqual(report["daily_metrics_exported"], 1)


if __name__ == "__main__":
    unittest.main()
