import unittest
from datetime import datetime, timezone, timedelta

from bestflow.modules.patient_flow import MovementEvent, analyze_patient_flow

UTC = timezone.utc
BASE = datetime(2026, 12, 22, 8, tzinfo=UTC)


class PatientFlowTests(unittest.TestCase):
    def test_aggregates_events_and_limits_claims(self):
        rows = [
            MovementEvent("e1", "p1", "admission", BASE, destination_location="Ward A"),
            MovementEvent("e2", "p1", "transfer", BASE + timedelta(minutes=30), "Ward A", "Ward B"),
            MovementEvent("e3", "p2", "discharge", BASE + timedelta(hours=1), source_location="Ward C"),
        ]
        payload = analyze_patient_flow(rows, as_of=BASE + timedelta(hours=2)).to_dict()["payload"]
        self.assertEqual(payload["admission_count"], 1)
        self.assertEqual(payload["transfer_count"], 1)
        self.assertEqual(payload["distinct_patient_refs"], 2)
        self.assertEqual(payload["mean_minutes_between_events_per_patient"], 30.0)
        self.assertEqual(payload["events_by_type_and_location"]["transfer:Ward B"], 1)

    def test_sorts_each_patient_timeline_before_computing_gaps(self):
        rows = [
            MovementEvent("e2", "p1", "transfer", BASE + timedelta(minutes=30)),
            MovementEvent("e1", "p1", "admission", BASE),
        ]
        payload = analyze_patient_flow(rows, as_of=BASE + timedelta(hours=1)).to_dict()["payload"]
        self.assertEqual(payload["mean_minutes_between_events_per_patient"], 30.0)

    def test_rejects_duplicate_and_future_events(self):
        row = MovementEvent("e1", "p1", "admission", BASE)
        with self.assertRaises(ValueError):
            analyze_patient_flow([row, row], as_of=BASE)
        with self.assertRaises(ValueError):
            analyze_patient_flow([MovementEvent("e2", "p2", "admission", BASE + timedelta(days=1))], as_of=BASE)

    def test_rejects_unknown_event_and_naive_time(self):
        with self.assertRaises(ValueError):
            analyze_patient_flow([MovementEvent("e1", "p1", "cancel", BASE)], as_of=BASE)
        with self.assertRaises(ValueError):
            analyze_patient_flow([MovementEvent("e1", "p1", "admission", datetime(2026, 12, 22))], as_of=BASE)

    def test_rejects_invalid_location(self):
        with self.assertRaises(ValueError):
            analyze_patient_flow([MovementEvent("e1", "p1", "admission", BASE, destination_location=" ")], as_of=BASE)


if __name__ == "__main__":
    unittest.main()
