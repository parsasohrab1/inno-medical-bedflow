import unittest
from datetime import datetime, timedelta, timezone

from bestflow.models import forecast_hourly_series
from bestflow.modules.patient_flow.model import forecast_patient_flow
from bestflow.modules.workforce.model import forecast_workforce_demand


class ForecastQualityTests(unittest.TestCase):
    def test_invalid_series(self):
        for value in (float("nan"), float("inf"), float("-inf"), True, -1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                forecast_hourly_series([1] * 48 + [value])

    def test_freshness_and_observation_time(self):
        end = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for forecast, fields in (
            (forecast_patient_flow, {"event_type": "transfer", "count": 1}),
            (forecast_workforce_demand, {"role": "nurse", "required_headcount": 1}),
        ):
            rows = [dict(fields, timestamp=end - timedelta(hours=i)) for i in range(49)]
            with self.subTest(model=forecast.__name__):
                for invalid in ([], rows[:-1]):
                    with self.assertRaises(ValueError):
                        forecast(invalid, as_of=end)
                for minutes in (60, 120):
                    with self.assertRaisesRegex(ValueError, "Latest hourly"):
                        forecast(rows, as_of=end + timedelta(minutes=minutes))
                result = forecast(rows, as_of=end + timedelta(minutes=59))
                self.assertEqual(result.data_as_of, end.isoformat())
                self.assertEqual(result.payload["timestamps"][0],
                                 (end + timedelta(hours=1)).isoformat())
