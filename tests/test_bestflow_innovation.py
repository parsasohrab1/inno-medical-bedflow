import io
import json
import unittest
from bestflow.api.app import create_app

def call(path, document):
    body=json.dumps(document).encode()
    capture={}
    def respond(status, headers):
        capture["status"]=status
    value=b"".join(create_app()({"REQUEST_METHOD":"POST","PATH_INFO":path,
        "CONTENT_TYPE":"application/json","CONTENT_LENGTH":str(len(body)),
        "wsgi.input":io.BytesIO(body)},respond))
    return capture["status"],json.loads(value)

class InnovationTests(unittest.TestCase):
    def test_sentinel_flags_and_gaps(self):
        rows=[{"date":"2025-01-01","staffed":10,"occupied":8},
              {"date":"2025-01-03","staffed":10,"occupied":12}]
        status,res=call("/api/v1/innovation/capacity-sentinel",{"observations":rows})
        self.assertEqual(status,"200 OK")
        self.assertEqual(res["data_quality"],"partial")
        codes={n["code"] for n in res["payload"]["notices"]}
        self.assertIn("missing_calendar_days",codes)
        self.assertIn("occupied_exceeds_staffed",codes)
    def test_sentinel_reject_duplicate_and_bool(self):
        row={"date":"2025-01-01","staffed":True,"occupied":1}
        self.assertTrue(call("/api/v1/innovation/capacity-sentinel",{"observations":[row]})[0].startswith("400"))
    def test_surge_excess_is_not_capped(self):
        sample={"staffed_beds":10,"occupied_beds":9,"daily_arrivals":5,
                "daily_departures":2,"horizon_days":3,
                "scenarios":[{"name":"baseline","arrival_multiplier":1,"capacity_delta":0}]}
        status,res=call("/api/v1/innovation/surge-lab",sample)
        self.assertEqual(status,"200 OK")
        self.assertEqual(res["result_type"],"scenario")
        self.assertEqual(res["payload"]["scenarios"][0]["trajectory"][0]["projected_occupied"],12)
        self.assertEqual(res["payload"]["scenarios"][0]["days_above_capacity"],3)
    def test_surge_negative_capacity(self):
        sample={"staffed_beds":10,"occupied_beds":9,"daily_arrivals":5,
                "daily_departures":2,"horizon_days":3,
                "scenarios":[{"name":"bad","arrival_multiplier":1,"capacity_delta":-10}]}
        self.assertTrue(call("/api/v1/innovation/surge-lab",sample)[0].startswith("400"))
    def test_modelwatch_flags(self):
        rows=[{"date":f"2025-01-{i:02}","actual":10,"predicted":10 if i<=2 else 20,"baseline":10} for i in range(1,5)]
        status,res=call("/api/v1/innovation/model-watch",{"observations":rows})
        self.assertEqual(status,"200 OK")
        self.assertIn("error_growth_review",res["payload"]["flags"])
        self.assertIn("baseline_outperforms_model",res["payload"]["flags"])
    def test_modelwatch_finite(self):
        rows=[{"date":f"2025-01-{i:02}","actual":10,"predicted":10,"baseline":10} for i in range(1,5)]
        rows[0]["predicted"]=float("nan")
        self.assertTrue(call("/api/v1/innovation/model-watch",{"observations":rows})[0].startswith("400"))
