import unittest
from inno_medical_bedflow import baseline


class TestUtahBaseline(unittest.TestCase):
    def _rows(self, n=42):
        return [{
            "study_day": day,
            "mean_concurrent_occupied_rooms": float(day),
            "peak_concurrent_occupied_rooms": float(day + 2),
        } for day in range(1, n + 1)]

    def test_rolling_origin_forecasts_have_no_future_leakage(self):
        rows = self._rows()
        first = baseline.rolling_origin_backtest(rows, initial_train=28, horizon=7, step=7)
        changed_future = [dict(row) for row in rows]
        for row in changed_future[28:]:
            row["mean_concurrent_occupied_rooms"] += 1000
            row["peak_concurrent_occupied_rooms"] += 1000
        second = baseline.rolling_origin_backtest(changed_future, initial_train=28, horizon=7, step=7)
        first_predictions = [r["predicted"] for r in first["forecasts"] if r["origin_study_day"] == 28]
        second_predictions = [r["predicted"] for r in second["forecasts"] if r["origin_study_day"] == 28]
        self.assertEqual(first_predictions, second_predictions)

    def test_lag7_and_persistence_baselines(self):
        report = baseline.rolling_origin_backtest(self._rows(), initial_train=28, horizon=7, step=7)
        row = next(r for r in report["forecasts"]
                   if r["target"] == "mean_concurrent_occupied_rooms"
                   and r["strategy"] == "lag_7" and r["origin_study_day"] == 28)
        self.assertEqual(row["predicted"], 22.0)
        self.assertEqual(report["origin_count"], 2)
        self.assertEqual(len(report["summary"]), 8)

    def test_missing_study_days_are_not_imputed(self):
        rows = self._rows()
        rows.pop(10)
        with self.assertRaisesRegex(ValueError, "consecutive"):
            baseline.rolling_origin_backtest(rows)

    def test_rejects_short_series(self):
        with self.assertRaisesRegex(ValueError, "not enough"):
            baseline.rolling_origin_backtest(self._rows(30))

    def test_ses_is_training_only_and_forecasts_constant_level(self):
        history = [float(x) for x in range(1, 29)]
        alpha = baseline._select_ses_alpha(history)
        changed_future = [float(x) for x in range(1001, 1008)]
        self.assertEqual(alpha, baseline._select_ses_alpha(history))
        forecast = baseline._forecast(history, "simple_exponential_smoothing", 7)
        self.assertEqual(len(forecast), 7)
        self.assertTrue(all(value == forecast[0] for value in forecast))
        self.assertTrue(all(value < min(changed_future) for value in forecast))

    def test_ses_rejects_too_short_training_history(self):
        with self.assertRaisesRegex(ValueError, "at least eight"):
            baseline._forecast([1.0] * 7, "simple_exponential_smoothing", 7)


if __name__ == "__main__":
    unittest.main()
