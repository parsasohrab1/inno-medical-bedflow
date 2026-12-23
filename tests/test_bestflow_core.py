import unittest
from bestflow.core import ModuleRegistry, ModuleResult

class BestFlowCoreTests(unittest.TestCase):
    def test_result_envelope(self):
        value = ModuleResult.create(module="demo", payload={"n": 2}, result_type="scenario").to_dict()
        self.assertEqual(value["result_type"], "scenario")
        self.assertEqual(value["data_quality"], "ok")
        self.assertIn("generated_at", value)
    def test_invalid_result_type(self):
        with self.assertRaises(ValueError):
            ModuleResult.create(module="demo", payload={}, result_type="guess")
    def test_registry(self):
        registry = ModuleRegistry()
        registry.register("demo", lambda value: value * 2)
        self.assertEqual(registry.run("DEMO", value=4), 8)
        self.assertEqual(registry.names(), ("demo",))
        with self.assertRaises(ValueError):
            registry.register("demo", lambda: None)
        with self.assertRaises(KeyError):
            registry.run("missing")

if __name__ == "__main__":
    unittest.main()
