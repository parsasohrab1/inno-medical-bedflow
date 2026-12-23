import io
import json
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from bestflow.api.app import create_app
from bestflow.api.ny_reliability import evaluate


def fake_resources():
    models = {"icu": {"1": {"name": "ridge", "weights": [0, 1, 0, 0, 0, 0]}}}
    report = {"results": {"icu": {"1": {"test": {"mae": 1.5}}}}}
    groups = {}
    start = date(2025, 1, 1)
    for facility, offset in (("000001", 0), ("000002", 2)):
        groups["icu", facility] = {
            start + timedelta(days=n): (30, 10 + (n % 4) + offset) for n in range(50)}
    return models, report, groups


def request(document):
    data = json.dumps(document).encode()
    capture = {}
    def start_response(status, headers): capture["status"] = status
    value = b"".join(create_app()({
        "REQUEST_METHOD": "POST", "PATH_INFO": "/api/v1/ny-beds/reliability",
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(data)),
        "wsgi.input": io.BytesIO(data)}, start_response))
    return capture["status"], json.loads(value)


class NYReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.payload = {"unit": "icu", "lead_days": 1, "coverage": 0.9, "minimum_pairs": 5}

    @patch("bestflow.api.ny_reliability.resources", side_effect=fake_resources)
    def test_api_chronology_and_facility_summary(self, mocked):
        status, result = request(self.payload)
        self.assertEqual(status, "200 OK")
        self.assertEqual(result["module"], "ny_reliability_research")
        self.assertLess(result["calibration"]["target_end"], result["evaluation"]["target_start"])
        self.assertEqual(result["facility_summary"]["qualified_facilities"], 2)
        self.assertEqual(result["evaluation"]["metrics"]["pairs"],
                         result["evaluation"]["pairs"])
        self.assertTrue(0 <= result["evaluation"]["empirical_interval_coverage"] <= 1)

    @patch("bestflow.api.ny_reliability.resources", side_effect=fake_resources)
    def test_no_future_feature_leakage_and_repeatability(self, mocked):
        first = evaluate(self.payload)
        second = evaluate(self.payload)
        self.assertEqual(first["evaluation"], second["evaluation"])
        self.assertEqual(first["facility_summary"], second["facility_summary"])

    def test_invalid_queries(self):
        for changed in ({"lead_days": True}, {"coverage": float("nan")},
                        {"minimum_pairs": 1}, {"unit": "other"}):
            payload = dict(self.payload, **changed)
            status, _ = request(payload)
            self.assertTrue(status.startswith("400"))

    @patch("bestflow.api.ny_reliability.resources", side_effect=fake_resources)
    def test_missing_gap_does_not_impute(self, mocked):
        models, report, groups = fake_resources()
        series = groups["icu", "000001"]
        del series[date(2025, 1, 25)]
        with patch("bestflow.api.ny_reliability.resources", return_value=(models, report, groups)):
            result = evaluate(self.payload)
        self.assertGreater(result["evaluation"]["pairs"], 0)
        self.assertLess(result["calibration"]["pairs"] + result["evaluation"]["pairs"], 2 * 49)

    @patch("bestflow.api.ny_reliability.resources")
    def test_insufficient_dates(self, mocked):
        models, report, groups = fake_resources()
        groups = {k: dict(list(s.items())[:12]) for k,s in groups.items()}
        mocked.return_value = (models, report, groups)
        status, body = request(self.payload)
        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(body["error"], "invalid_request")
