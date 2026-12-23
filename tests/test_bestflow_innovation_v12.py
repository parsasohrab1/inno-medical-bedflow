import io
import json
import unittest
from bestflow.api.app import create_app

def request(path, data):
    raw = json.dumps(data).encode()
    capture = {}
    def start_response(status, headers):
        capture["status"] = status
    result = b"".join(create_app()({
        "REQUEST_METHOD": "POST", "PATH_INFO": path,
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw)}, start_response))
    return capture["status"], json.loads(result)

def sample(start=1, n=20, month=1):
    return [{"date": f"2025-{month:02}-{i:02}", "actual": 10+i%3, "predicted": 11+i%3}
            for i in range(start, start+n)]

class InnovationV12Tests(unittest.TestCase):
    def test_conformal_calibration(self):
        path = "/api/v1/innovation/uncertainty-lab"
        status, out = request(path, {"coverage": 0.9, "calibration": sample(),
                                     "evaluation": sample(n=4, month=2)})
        self.assertEqual(status, "200 OK")
        self.assertEqual(out["payload"]["radius"], 1)
        self.assertEqual(out["payload"]["empirical_coverage"], 1)
        self.assertFalse(out["payload"]["infinite_radius"])

    def test_conformal_infinite_quantile(self):
        path = "/api/v1/innovation/uncertainty-lab"
        status, out = request(path, {"coverage": 0.99, "calibration": sample(n=10),
                                     "evaluation": sample(n=4, month=2)})
        self.assertEqual(status, "200 OK")
        self.assertIsNone(out["payload"]["radius"])
        self.assertIsNone(out["payload"]["intervals"][0]["upper"])

    def test_conformal_leakage_rejected(self):
        path = "/api/v1/innovation/uncertainty-lab"
        self.assertTrue(request(path, {"coverage": .9, "calibration": sample(),
                                       "evaluation": sample(start=20,n=4)})[0].startswith("400"))

    def test_conformal_rejects_bool_and_bad_values(self):
        path = "/api/v1/innovation/uncertainty-lab"
        self.assertTrue(request(path, {"coverage": True, "calibration": sample(),
                                       "evaluation": sample(n=4,month=2)})[0].startswith("400"))
        evaluation = sample(n=4,month=2)
        evaluation[0]["predicted"] = float("nan")
        self.assertTrue(request(path, {"coverage": .9, "calibration": sample(),
                                       "evaluation": evaluation})[0].startswith("400"))

    def test_facility_macro_micro_and_omissions(self):
        path = "/api/v1/innovation/facility-scorecard"
        rows = [
            {"facility": "A", "date": f"2025-01-{i:02}", "actual": 10, "predicted": 11, "baseline": 12}
            for i in range(1, 5)]
        rows += [
            {"facility": "B", "date": f"2025-01-{i:02}", "actual": 10, "predicted": 13, "baseline": 11}
            for i in range(1, 3)]
        rows += [{"facility": "C", "date": "2025-01-01", "actual": 10, "predicted": 10, "baseline": 10}]
        status, out = request(path, {"observations": rows, "minimum_pairs": 2})
        self.assertEqual(status, "200 OK")
        self.assertEqual(out["payload"]["macro_mae"], 2)
        self.assertEqual(out["payload"]["micro_mae"], 1.6667)
        self.assertEqual(out["payload"]["qualified_facilities"], 2)
        self.assertEqual(len(out["payload"]["omitted_facilities"]), 1)

    def test_facility_duplicate_and_invalid(self):
        path = "/api/v1/innovation/facility-scorecard"
        row = {"facility": "A", "date": "2025-01-01", "actual": 10, "predicted": 11, "baseline": 12}
        self.assertTrue(request(path, {"observations": [row,row], "minimum_pairs": 2})[0].startswith("400"))
        self.assertTrue(request(path, {"observations": [dict(row, actual=True)], "minimum_pairs": 2})[0].startswith("400"))

    def test_facility_no_eligible_group(self):
        path = "/api/v1/innovation/facility-scorecard"
        status, out = request(path, {"minimum_pairs": 2, "observations": [
            {"facility": "A", "date": "2025-01-01", "actual": 5, "predicted": 6, "baseline": 7}]})
        self.assertEqual(status, "200 OK")
        self.assertIsNone(out["payload"]["macro_mae"])
