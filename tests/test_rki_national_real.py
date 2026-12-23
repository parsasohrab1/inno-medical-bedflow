import io
import json
import unittest
from datetime import date
from bestflow.data.rki_national import archive
from bestflow.api.app import create_app

def request(payload):
    body = json.dumps(payload).encode()
    capture = {}
    def start_response(status, headers): capture["status"] = status
    value = b"".join(create_app()({
        "REQUEST_METHOD": "POST", "PATH_INFO": "/api/v1/rki-national/history",
        "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body)}, start_response))
    return capture["status"], json.loads(value)

class RkiNationalArchiveTests(unittest.TestCase):
    def test_frozen_real_archive_source(self):
        rows = archive()
        self.assertEqual(set(rows), {"ERWACHSENE", "NICU", "PICU"})
        self.assertTrue(all(len(v) == 2469 for v in rows.values()))
        self.assertEqual(rows["ERWACHSENE"][date(2026, 12, 22)]["occupied"], 10057)
        self.assertEqual(rows["ERWACHSENE"][date(2026, 12, 22)]["free"], 1692)
        self.assertEqual(rows["NICU"][date(2026, 12, 22)]["occupied"], 838)
        self.assertEqual(rows["PICU"][date(2026, 12, 22)]["occupied"], 278)

    def test_last_day_api_and_provenance(self):
        status, response = request({"group":"ERWACHSENE","start_date":"2026-12-22","end_date":"2026-12-22"})
        self.assertEqual(status, "200 OK")
        self.assertEqual(response["module"], "rki_national_icu_history")
        self.assertEqual(response["result_type"], "observed")
        self.assertEqual(response["payload"]["source_license"], "CC-BY-4.0")
        self.assertEqual(response["payload"]["observations"], 1)
        self.assertEqual(response["payload"]["latest"]["reported_capacity"], 11749)

    def test_group_not_combined(self):
        for group, expected in (("NICU", 838), ("PICU", 278)):
            status, response = request({"group":group,"start_date":"2026-12-22","end_date":"2026-12-22"})
            self.assertEqual(status, "200 OK")
            self.assertEqual(response["payload"]["latest"]["occupied"], expected)

    def test_invalid_queries(self):
        valid={"group":"NICU","start_date":"2026-12-01","end_date":"2026-12-22"}
        for update in ({"group":"all"}, {"start_date":"2027-01-01"},
                       {"end_date":"2025-01-01"}, {"start_date":"2020-01-01"},
                       {"start_date":None}):
            status,_=request(dict(valid,**update))
            self.assertEqual(status,"400 Bad Request")
