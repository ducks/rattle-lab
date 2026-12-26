"""Integrity checks for the frozen question pilot."""

import json
import unittest
from pathlib import Path

from solver.pilot_report import validate


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("solver/pilot.json").read_text())

    def test_transcripts(self):
        validate(self.data)

    def test_missing_case(self):
        self.data["runs"].pop(0)
        with self.assertRaisesRegex(ValueError, "missing or duplicate arm"):
            validate(self.data)

    def test_corrupt_label(self):
        self.data["runs"][0]["rows"][0][2] += 1
        with self.assertRaisesRegex(ValueError, "wrong oracle answer"):
            validate(self.data)

    def test_swapped_evidence(self):
        records = [
            r
            for r in self.data["runs"]
            if r.get("exhaustion", {}).get("status") == "passed"
        ]
        records[0]["exhaustion"] = records[1]["exhaustion"]
        with self.assertRaisesRegex(ValueError, "wrong checker input"):
            validate(self.data)
