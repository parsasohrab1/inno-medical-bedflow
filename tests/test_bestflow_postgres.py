import unittest
from datetime import datetime, timezone

from bestflow.core.contracts import ModuleResult, ModuleStatus
from bestflow.data.postgres import PostgresResultStore, _aware_timestamp


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, query, params):
        self.connection.calls.append((query, params))
    def fetchone(self):
        return self.connection.row


class FakeConnection:
    def __init__(self, row=None):
        self.row, self.calls = row, []
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def cursor(self):
        return FakeCursor(self)


class PostgresStoreTests(unittest.TestCase):
    def setUp(self):
        self.connection = FakeConnection()
        self.store = PostgresResultStore(lambda: self.connection)
        self.result = ModuleResult.create(module="emergency_flow", payload={"visit_count": 4},
            data_as_of="2026-12-22T10:00:00+00:00", data_quality=ModuleStatus.OK,
            limitations=("synthetic test data",))

    def test_save_uses_parameterized_insert_and_json_payload(self):
        run_id = self.store.save(self.result)
        self.assertEqual(len(run_id), 36)
        query, params = self.connection.calls[0]
        self.assertIn("INSERT INTO bestflow_module_results", query)
        self.assertEqual(params[0], run_id)
        self.assertEqual(params[6], "observed")
        self.assertEqual(params[7], '{"visit_count": 4}')
        self.assertEqual(params[8], '["synthetic test data"]')

    def test_get_returns_none_when_missing(self):
        self.assertIsNone(self.store.get("not-found"))
        self.assertIn("WHERE run_id = %s", self.connection.calls[0][0])

    def test_get_maps_persisted_row(self):
        self.connection.row = ("id-1", "emergency_flow", "1.0",
            datetime(2026, 12, 22, tzinfo=timezone.utc), None, "ok", "predicted",
            {"visit_count": 7}, [])
        result = self.store.get("id-1")
        self.assertEqual(result["result_type"], "predicted")
        self.assertEqual(result["payload"]["visit_count"], 7)

    def test_rejects_non_module_result(self):
        with self.assertRaises(TypeError):
            self.store.save({"payload": {}})

    def test_timestamp_must_be_timezone_aware(self):
        with self.assertRaises(ValueError):
            _aware_timestamp("2026-12-22T10:00:00", "data_as_of")


if __name__ == "__main__":
    unittest.main()
