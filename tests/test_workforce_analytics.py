import unittest
from datetime import datetime, timezone, timedelta

from bestflow.modules.workforce import ShiftAssignment, analyze_staffing_coverage

UTC = timezone.utc
BASE = datetime(2026, 12, 22, 8, tzinfo=UTC)


class WorkforceCoverageTests(unittest.TestCase):
    def test_aggregates_role_coverage_and_staff_hours(self):
        rows = [
            ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=8), 5, 4),
            ShiftAssignment("s2", "doctor", BASE, BASE + timedelta(hours=8), 2, 2),
        ]
        payload = analyze_staffing_coverage(rows, as_of=BASE).to_dict()["payload"]
        self.assertEqual(payload["understaffed_shift_count"], 1)
        self.assertEqual(payload["overall_coverage_percent"], 85.71)
        self.assertEqual(payload["role_coverage"]["nurse"]["coverage_percent"], 80.0)
        self.assertEqual(payload["required_staff_hours"], 56.0)
        self.assertEqual(payload["assigned_staff_hours"], 48.0)
        self.assertEqual(payload["role_coverage"]["nurse"]["understaffed_minutes"], 480.0)

    def test_detects_understaffed_time_windows(self):
        rows = [
            ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=8), 5, 5),
            ShiftAssignment("s2", "nurse", BASE + timedelta(hours=2), BASE + timedelta(hours=6), 2, 1),
        ]
        payload = analyze_staffing_coverage(rows, as_of=BASE).to_dict()["payload"]
        # The second assignment creates a shortfall only during its four-hour overlap.
        self.assertEqual(payload["role_coverage"]["nurse"]["understaffed_minutes"], 240.0)
        self.assertEqual(payload["role_coverage"]["nurse"]["understaffed_intervals"], 1)

    def test_rejects_invalid_shift_and_counts(self):
        with self.assertRaises(ValueError):
            analyze_staffing_coverage([ShiftAssignment("s1", "nurse", BASE, BASE, 2, 1)], as_of=BASE)
        with self.assertRaises(ValueError):
            analyze_staffing_coverage([ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=1), -1, 1)], as_of=BASE)
        with self.assertRaises(ValueError):
            analyze_staffing_coverage([ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=1), 2, 1), ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=1), 2, 1)], as_of=BASE)
        with self.assertRaises(ValueError):
            analyze_staffing_coverage([ShiftAssignment("s1", "nurse", BASE, BASE + timedelta(hours=1), 2.5, 1)], as_of=BASE)

    def test_empty_input_is_partial(self):
        result = analyze_staffing_coverage([], as_of=BASE).to_dict()
        self.assertEqual(result["data_quality"], "partial")
        self.assertIsNone(result["payload"]["overall_coverage_percent"])


if __name__ == "__main__":
    unittest.main()
