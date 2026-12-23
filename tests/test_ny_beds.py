import unittest
from datetime import date, timedelta
from bestflow.models.ny_beds import examples, features, predict


class BedForecastTests(unittest.TestCase):
    def setUp(self):
        self.day = date(2022, 3, 1)
        self.data = {self.day - timedelta(days=i): (40, 30) for i in range(28)}

    def test_future_changes_do_not_change_features(self):
        before = features(self.data, self.day, 7)
        self.data[self.day + timedelta(days=7)] = (80, 60)
        self.assertEqual(features(self.data, self.day, 7), before)
        self.assertEqual(before, [1, 30, 30, 30, 30, 40])

    def test_target_uses_exact_date(self):
        self.data[self.day + timedelta(days=3)] = (40, 38)
        groups = {("icu", "A"): self.data}
        self.assertNotIn(38, examples(groups, "icu", 1)[1])
        self.assertIn(38, examples(groups, "icu", 3)[1])

    def test_insufficient_data_and_prediction(self):
        model = {str(i): {"weights": [0, 1, 0, 0, 0, 0]} for i in range(1, 8)}
        self.assertEqual(predict(model, self.data, self.day), [30] * 7)
        self.assertEqual(predict(model, {self.day: (40, 30)}, self.day), [None] * 7)
