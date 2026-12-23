import os
import tempfile
from pathlib import Path
from unittest.mock import patch
import io
import json
import unittest

from bestflow.api import create_app


class BestFlowApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()

    def request(self, path, method="GET", payload=None, content_type="application/json"):
        body = json.dumps(payload).encode("utf-8") if payload is not None else b""
        environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "CONTENT_TYPE": content_type,
                   "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        captured = {}
        def start_response(status, headers):
            captured["status"], captured["headers"] = status, dict(headers)
        response = b"".join(self.app(environ, start_response))
        captured["body"] = json.loads(response.decode("utf-8"))
        return captured

    def test_health_and_module_discovery(self):
        self.assertEqual(self.request("/health")["body"]["status"], "ok")
        self.assertEqual(self.request("/api/v1/modules")["body"]["modules"], ["emergency_flow", "patient_flow", "workforce_coverage", "patient_flow_forecast", "workforce_demand_forecast", "icu_capacity_intelligence", "capacity_sentinel", "surge_lab", "model_watch", "uncertainty_lab", "facility_scorecard", "rki_national_icu_history"])

    def test_emergency_summary_contract_does_not_echo_visit_ids(self):
        result = self.request("/api/v1/emergency/summary", "POST", {
            "as_of": "2026-12-22T12:00:00+00:00", "visits": [
                {"visit_id": "synthetic-1", "arrived_at": "2026-12-22T10:00:00+00:00", "assessment_started_at": "2026-12-22T10:20:00+00:00"},
                {"visit_id": "synthetic-2", "arrived_at": "2026-12-22T11:00:00+00:00"}]})
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["body"]["payload"]["visit_count"], 2)
        self.assertEqual(result["body"]["payload"]["waiting_count_as_of"], 2)
        self.assertNotIn("synthetic-1", json.dumps(result["body"]))
        self.assertEqual(result["body"]["result_type"], "observed")

    def test_rejects_timezone_naive_timestamps(self):
        result = self.request("/api/v1/emergency/summary", "POST", {"as_of": "2026-12-22T12:00:00", "visits": []})
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertEqual(result["body"]["error"], "invalid_request")

    def test_rejects_non_string_visit_identifier(self):
        result = self.request("/api/v1/emergency/summary", "POST", {"as_of": "2026-12-22T12:00:00+00:00", "visits": [{"visit_id": [], "arrived_at": "2026-12-22T10:00:00+00:00"}]})
        self.assertEqual(result["status"], "400 Bad Request")

    def test_rejects_wrong_content_type_and_method(self):
        wrong_type = self.request("/api/v1/emergency/summary", "POST", {}, "text/plain")
        wrong_method = self.request("/health", "POST", {})
        self.assertEqual(wrong_type["status"], "415 Unsupported Media Type")
        self.assertEqual(wrong_method["status"], "405 Method Not Allowed")

    def test_dashboard_is_served_from_same_origin(self):
        captured = {}
        def start_response(status, headers):
            captured["status"], captured["headers"] = status, dict(headers)
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/dashboard", "wsgi.input": io.BytesIO(b"")}
        body = b"".join(self.app(environ, start_response)).decode("utf-8")
        self.assertEqual(captured["status"], "200 OK")
        self.assertEqual(captured["headers"]["Content-Type"], "text/html; charset=utf-8")
        self.assertIn("Hospital operations overview", body)
        for section in ("overview", "emergency", "patient", "workforce", "forecasts", "icu", "realdata", "quality"):
            self.assertIn('id="' + section + '"', body)
        self.assertIn("Load demo data", body)
        self.assertIn("MatchRN real-world workforce research", body)
        self.assertIn("/api/v1/workforce/research-metrics", body)
        self.assertIn("/api/v1/patient-flow/forecast", body)
        self.assertIn("/api/v1/icu-capacity/research-metrics", body)
        self.assertIn("/api/v1/emergency/summary", body); self.assertIn("Real-data occupancy study", body); self.assertIn("0.925", body); self.assertIn("hive.utah.edu/records/en89r-kqb67", body)

    @unittest.skipUnless(os.getenv("BESTFLOW_RUN_RESEARCH") == "1", "requires local research artifacts")
    def test_icu_capacity_research_metrics_endpoint(self):
        result = self.request("/api/v1/icu-capacity/research-metrics")
        self.assertEqual(result["status"], "200 OK")
        body = result["body"]
        self.assertEqual(body["module"], "icu_capacity_intelligence")
        self.assertEqual(body["training"]["daily_observations"], 1111)
        self.assertEqual(body["training"]["rolling_origins"], 27)
        self.assertEqual(body["latest_observed"]["date"], "2023-04-04")
        self.assertEqual(body["models"]["occupied_adult_icu_beds"]["strategy"], "seasonal_naive_7")
        self.assertAlmostEqual(body["models"]["occupied_adult_icu_beds"]["validation_mae"], 158.708995, places=5)

    @unittest.skipUnless(os.getenv("BESTFLOW_RUN_RESEARCH") == "1", "requires local research artifacts")
    def test_workforce_research_metrics_endpoint(self):
        result = self.request("/api/v1/workforce/research-metrics")
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["body"]["module"], "workforce_research_baseline")
        self.assertEqual(result["body"]["rows"], 1962)
        self.assertEqual(result["body"]["split"]["train_hospitals"], 19)
        self.assertIn("patient_assignment", result["body"]["metrics"])
        validation = result["body"]["repeated_group_validation"]
        self.assertEqual(validation["results"]["patient_assignment"]["folds_completed"], 10)
        self.assertEqual(validation["results"]["nasa_tlx_workload"]["folds_completed"], 10)
        self.assertAlmostEqual(validation["results"]["patient_assignment"]["summary"]["mae"]["mean"], 1.4266314132, places=6)

    @unittest.skipUnless(os.getenv("BESTFLOW_RUN_RESEARCH") == "1", "requires local research artifacts")
    def test_workforce_research_prediction_endpoint(self):
        features = {"disziplin.di":"medical","C2.1":"day","shiftlength":8.5,"C2.6":1,
                    "C2.10.a":0,"C2.10.b":0,"C2.10.c":0,"patients":18,"RNs":3,
                    "other":1,"age":35}
        result = self.request("/api/v1/workforce/research-predict", "POST",
                              {"model":"patient_assignment","features":features})
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["body"]["result_type"], "predicted")
        self.assertIsInstance(result["body"]["prediction"], float)

    def test_research_without_artifacts(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, BESTFLOW_ARTIFACT_ROOT=root):
            for module in ("icu-capacity", "workforce"):
                response = self.request(f"/api/v1/{module}/research-metrics")
                self.assertEqual(response["status"], "503 Service Unavailable")
            response = self.research_prediction()
            self.assertEqual(response["status"], "503 Service Unavailable")
            self.assertEqual(response["body"]["error"], "model_unavailable")

    def research_prediction(self):
        from bestflow.api.workforce_research import FEATURES
        return self.request("/api/v1/workforce/research-predict", "POST", {
            "model": "patient_assignment", "features": dict.fromkeys(FEATURES)
        })

    def test_research_with_synthetic_artifacts(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, BESTFLOW_ARTIFACT_ROOT=root):
            icu = Path(root) / "rki_icu"
            icu.mkdir()
            (icu / "trained_model.json").write_text(json.dumps({
                "artifact_type": "bestflow_rki_icu_capacity_baseline",
                "training": {"daily_observations": 12}
            }))
            result = self.request("/api/v1/icu-capacity/research-metrics")
            self.assertEqual(result["status"], "200 OK")
            self.assertEqual(result["body"]["training"]["daily_observations"], 12)
            workforce = Path(root) / "matchrn"
            workforce.mkdir()
            (workforce / "metrics.json").write_text(json.dumps({"rows": 15}))
            result = self.request("/api/v1/workforce/research-metrics")
            self.assertEqual(result["status"], "200 OK")
            self.assertEqual(result["body"]["rows"], 15)
            (workforce / "matchrn_patient_assignment.joblib").touch()
            with patch("bestflow.api.workforce_research._predict", return_value=2.3456):
                result = self.research_prediction()
                self.assertEqual(result["status"], "200 OK")
                self.assertEqual(result["body"]["prediction"], 2.346)

    def test_unknown_route(self):
        self.assertEqual(self.request("/missing")["status"], "404 Not Found")


if __name__ == "__main__":
    unittest.main()
