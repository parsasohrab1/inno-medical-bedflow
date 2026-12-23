import unittest
from datetime import datetime, timedelta, timezone
from bestflow.models import forecast_hourly_series
from bestflow.modules.patient_flow.model import forecast_patient_flow
from bestflow.modules.workforce.model import forecast_workforce_demand

UTC = timezone.utc
START = datetime(2026, 12, 1, tzinfo=UTC)
AS_OF = START + timedelta(hours=71)

class ForecastModelTests(unittest.TestCase):
    def test_hourly_model_uses_chronological_holdout(self):
        values = [10 + (i % 24) for i in range(72)]
        result = forecast_hourly_series(values, horizon=12)
        self.assertEqual(result["model"], "seasonal_naive_24")
        self.assertEqual(result["validation"]["method"], "rolling_origin_one_step")
        self.assertEqual(result["forecast"][:3], [10.0, 11.0, 12.0])

    def test_rejects_short_or_invalid_series(self):
        with self.assertRaises(ValueError):
            forecast_hourly_series([1] * 48)
        with self.assertRaises(ValueError):
            forecast_hourly_series([1] * 47 + [-1])
        with self.assertRaises(ValueError):
            forecast_hourly_series([1] * 48, horizon=169)

    def test_patient_flow_forecast(self):
        history = [{"timestamp": START + timedelta(hours=i), "event_type": "admission", "count": 5 + i % 24} for i in range(72)]
        result = forecast_patient_flow(history, as_of=AS_OF, horizon_hours=6).to_dict()
        self.assertEqual(result["result_type"], "predicted")
        self.assertEqual(result["module"], "patient_flow_forecast")
        self.assertEqual(result["payload"]["event_forecasts"]["admission"]["model"], "seasonal_naive_24")
        self.assertEqual(len(result["payload"]["timestamps"]), 6)

    def test_workforce_forecast_by_role(self):
        history = [{"timestamp": START + timedelta(hours=i), "role": "Nurse", "required_headcount": 8 + i % 24} for i in range(72)]
        result = forecast_workforce_demand(history, as_of=AS_OF, horizon_hours=4).to_dict()
        self.assertEqual(result["result_type"], "predicted")
        self.assertEqual(result["payload"]["role_demand_forecasts"]["nurse"]["forecast"], [8.0, 9.0, 10.0, 11.0])

    def test_rejects_gapped_history(self):
        history = [{"timestamp": START + timedelta(hours=i * 2), "role": "nurse", "required_headcount": 4} for i in range(48)]
        with self.assertRaises(ValueError):
            forecast_workforce_demand(history, as_of=START + timedelta(days=5))

    def test_weekly_seasonal_candidate_and_empirical_interval(self):
        values = [float(i % 168) for i in range(504)]
        result = forecast_hourly_series(values, horizon=12)
        self.assertEqual(result["model"], "seasonal_naive_168")
        self.assertEqual(result["validation"]["method"], "rolling_origin_one_step")
        self.assertGreaterEqual(result["validation"]["origins"], 1)
        band = result["prediction_interval"]
        self.assertEqual(band["level"], 0.90)
        self.assertEqual(len(band["lower"]), 12)
        self.assertEqual(len(band["upper"]), 12)
        self.assertTrue(all(lo <= point <= hi for lo, point, hi in zip(
            band["lower"], result["forecast"], band["upper"])))

if __name__ == "__main__":
    unittest.main()
