import json
import tempfile
import unittest
from pathlib import Path

from bestflow.prepare_icu import ARCHIVE, NATIONAL, prepare


class PrepareICU(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name) / "raw"
        self.models = Path(tmp.name) / "processed"
        self.model = self.models / "rki_icu/trained_model.json"

    def test_split_snapshots_and_repeat(self):
        self.assertEqual(prepare(ARCHIVE, self.raw, self.models), 8)
        self.assertEqual(prepare(ARCHIVE, self.raw, self.models), 0)
        for day in ("2023-04-04", "2026-12-21"):
            csv = self.raw / "rki_icu" / day / NATIONAL
            self.assertTrue(csv.read_text().splitlines()[-1].startswith(day))
        self.assertEqual(json.loads(self.model.read_text())["training"]["daily_observations"], 1111)

    def test_preserve_local_model(self):
        self.model.parent.mkdir(parents=True)
        self.model.write_text("{}")
        with self.assertRaises(FileExistsError):
            prepare(ARCHIVE, self.raw, self.models)
        self.assertFalse(self.raw.exists())
        self.assertEqual(self.model.read_text(), "{}")

    def test_reject_modified_bundle(self):
        bad = self.raw.parent / "bad.zip"
        bad.write_bytes(b"incorrect")
        with self.assertRaises(ValueError):
            prepare(bad, self.raw, self.models)
        self.assertFalse(self.raw.exists())
