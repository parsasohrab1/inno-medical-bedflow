import json
import io
import unittest
from bestflow.api.app import create_app
from bestflow.models.ny_selected import estimate


def request(path, payload=None):
    raw = json.dumps(payload).encode() if payload is not None else b""
    result = {}
    def start(status, headers):
        result["status"] = status
    body = b"".join(create_app()({
        "REQUEST_METHOD": "GET" if payload is None else "POST",
        "PATH_INFO": path, "CONTENT_LENGTH": str(len(raw)),
        "CONTENT_TYPE": "application/json", "wsgi.input": io.BytesIO(raw)}, start))
    return result["status"], json.loads(body)


class SelectedNYTest(unittest.TestCase):
    def test_artifact_and_metrics(self):
        status, report = request("/api/v1/ny-beds/research-metrics")
        self.assertEqual(status, "200 OK")
        self.assertEqual(report["test_year"], 2025)
        for unit in ("icu", "acute"):
            for lead in range(1, 8):
                item = report["results"][unit][str(lead)]
                self.assertEqual(len(item["validation"]), 4)
                self.assertEqual(item["selected"], min(item["validation"], key=lambda n: item["validation"][n]["mae"]))

    def test_historical_api(self):
        body = {"facility": "000583", "unit": "icu", "as_of": "2025-10-06"}
        status, res = request("/api/v1/ny-beds/historical-forecast", body)
        self.assertEqual(status, "200 OK")
        self.assertEqual(len(res["forecasts"]), 7)
        self.assertEqual(res["forecasts"][0]["date"], "2025-10-07")
        self.assertGreaterEqual(res["forecasts"][0]["predicted"], 0)
        self.assertTrue(any(f["predicted"] is None for f in res["forecasts"]))
        body["as_of"] = "2026-12-22"
        self.assertEqual(request("/api/v1/ny-beds/historical-forecast", body)[0], "400 Bad Request")

    def test_tree_format(self):
        spec = {"name": "random_forest", "scale": .5, "trees": [[0, 3, False, 4, 8], 2]}
        self.assertEqual(estimate(spec, [3]), 3)
        self.assertEqual(estimate(spec, [4]), 5)
