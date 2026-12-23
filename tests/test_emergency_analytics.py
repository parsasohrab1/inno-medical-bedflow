import unittest
from datetime import datetime, timezone, timedelta
from bestflow.modules.emergency import EmergencyVisit, analyze_emergency_flow
UTC = timezone.utc

class EmergencyAnalyticsTests(unittest.TestCase):
    def test_computes_wait_los_arrivals_and_open_queue(self):
        base = datetime(2026, 5, 1, 8, 0, tzinfo=UTC)
        visits = [EmergencyVisit("v1", base, base + timedelta(minutes=20), base + timedelta(minutes=100)),
                  EmergencyVisit("v2", base + timedelta(minutes=10), base + timedelta(minutes=40), base + timedelta(minutes=90)),
                  EmergencyVisit("v3", base + timedelta(minutes=65))]
        payload = analyze_emergency_flow(visits, as_of=base + timedelta(minutes=110)).to_dict()["payload"]
        self.assertEqual(payload["visit_count"], 3)
        self.assertEqual(payload["waiting_count_as_of"], 1)
        self.assertEqual(payload["mean_wait_to_assessment_minutes"], 25.0)
        self.assertEqual(payload["mean_completed_length_of_stay_minutes"], 90.0)
        self.assertEqual(payload["arrivals_by_hour"], {"08:00": 2, "09:00": 1})
    def test_empty_input_is_partial(self):
        result = analyze_emergency_flow([], as_of=datetime(2026, 5, 1, tzinfo=UTC))
        self.assertEqual(result.data_quality.value, "partial")
        self.assertIsNone(result.payload["mean_wait_to_assessment_minutes"])
    def test_rejects_duplicate_ids_and_naive_timestamps(self):
        now = datetime(2026, 5, 1, tzinfo=UTC)
        with self.assertRaises(ValueError):
            analyze_emergency_flow([EmergencyVisit("x", now), EmergencyVisit("x", now)], as_of=now)
        with self.assertRaises(ValueError):
            analyze_emergency_flow([EmergencyVisit("y", datetime(2026, 5, 1))], as_of=now)
    def test_rejects_non_chronological_events(self):
        now = datetime(2026, 5, 1, tzinfo=UTC)
        with self.assertRaises(ValueError):
            analyze_emergency_flow([EmergencyVisit("x", now, now - timedelta(minutes=1))], as_of=now)
    def test_rejects_events_after_observation_cutoff(self):
        now = datetime(2026, 5, 1, tzinfo=UTC)
        with self.assertRaises(ValueError):
            analyze_emergency_flow([EmergencyVisit("x", now, departed_at=now + timedelta(minutes=1))], as_of=now)

if __name__ == "__main__":
    unittest.main()
