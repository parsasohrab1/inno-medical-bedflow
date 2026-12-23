import io
import json
import unittest
from bestflow.api import create_app

class NewModuleApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()

    def request(self, path, payload):
        body = json.dumps(payload).encode()
        env = {"REQUEST_METHOD": "POST", "PATH_INFO": path, "CONTENT_TYPE": "application/json",
               "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        captured = {}
        def start(status, headers):
            captured["status"] = status
        response = b"".join(self.app(env, start))
        captured["body"] = json.loads(response)
        return captured

    def test_patient_flow_endpoint(self):
        result = self.request("/api/v1/patient-flow/summary", {"as_of":"2026-12-22T12:00:00Z","events":[
            {"event_id":"e1","patient_ref":"pseudo-1","event_type":"admission","occurred_at":"2026-12-22T09:00:00Z"},
            {"event_id":"e2","patient_ref":"pseudo-1","event_type":"transfer","occurred_at":"2026-12-22T10:00:00Z"}]})
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["body"]["module"], "patient_flow")
        self.assertEqual(result["body"]["payload"]["transfer_count"], 1)
        self.assertNotIn("pseudo-1", json.dumps(result["body"]))

    def test_workforce_endpoint(self):
        result = self.request("/api/v1/workforce/coverage", {"as_of":"2026-12-22T08:00:00Z","assignments":[
            {"assignment_id":"s1","role":"nurse","starts_at":"2026-12-22T08:00:00Z","ends_at":"2026-12-22T16:00:00Z","required_headcount":5,"assigned_headcount":4}]})
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["body"]["payload"]["overall_coverage_percent"], 80.0)

    def test_module_discovery_lists_all_modules(self):
        env = {"REQUEST_METHOD":"GET","PATH_INFO":"/api/v1/modules","wsgi.input":io.BytesIO(b"")}
        captured = {}
        def start(status, headers): captured["status"] = status
        body = json.loads(b"".join(self.app(env, start)))
        self.assertEqual(body["modules"], ["emergency_flow","patient_flow","workforce_coverage","patient_flow_forecast","workforce_demand_forecast","icu_capacity_intelligence","capacity_sentinel","surge_lab","model_watch","uncertainty_lab","facility_scorecard", "rki_national_icu_history"])

if __name__ == "__main__":
    unittest.main()
