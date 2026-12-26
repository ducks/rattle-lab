import json
import unittest
from pathlib import Path

from solver.deletion_report import validate


class DeletionTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("solver/deletion.json").read_text())

    def test_protocol(self):
        self.assertEqual(len(validate(self.data)), 60)

    def test_phase(self):
        self.data["runs"][0]["cover"]["phase"] = "invalid"
        with self.assertRaisesRegex(ValueError, "wrong cover phase"):
            validate(self.data)

    def test_incomplete(self):
        self.data["runs"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete or duplicate run"):
            validate(self.data)
