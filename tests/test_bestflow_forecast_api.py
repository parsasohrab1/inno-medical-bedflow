import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from bestflow.api import create_app

class ForecastApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()

    def request(self, path, payload):
        body = json.dumps(payload).encode()
        env = {"REQUEST_METHOD":"POST","PATH_INFO":path,"CONTENT_TYPE":"application/json",
               "CONTENT_LENGTH":str(len(body)),"wsgi.input":io.BytesIO(body)}
        captured = {}
        def start(status, headers): captured["status"] = status
        captured["body"] = json.loads(b"".join(self.app(env,start)))
        return captured

    def test_non_finite_request_is_rejected(self):
        for number in (float("nan"), float("inf"), float("-inf")):
            response = self.request("/api/v1/patient-flow/forecast", {"history": [number]})
            self.assertEqual(response["status"], "400 Bad Request")
            self.assertIn("finite", response["body"]["message"])

    def test_patient_forecast_endpoint(self):
        start = datetime(2026,12,1,tzinfo=timezone.utc)
        history = [{"timestamp":(start+timedelta(hours=i)).isoformat(),"event_type":"admission","count":i%24+2} for i in range(72)]
        result = self.request("/api/v1/patient-flow/forecast",{"as_of":(start+timedelta(hours=71)).isoformat(),"horizon_hours":6,"history":history})
        self.assertEqual(result["status"],"200 OK")
        self.assertEqual(result["body"]["result_type"],"predicted")

    def test_workforce_forecast_endpoint(self):
        start = datetime(2026,12,1,tzinfo=timezone.utc)
        history = [{"timestamp":(start+timedelta(hours=i)).isoformat(),"role":"nurse","required_headcount":i%24+4} for i in range(72)]
        result = self.request("/api/v1/workforce/forecast",{"as_of":(start+timedelta(hours=71)).isoformat(),"horizon_hours":6,"history":history})
        self.assertEqual(result["status"],"200 OK")
        self.assertEqual(result["body"]["module"],"workforce_demand_forecast")

if __name__ == "__main__":
    unittest.main()
