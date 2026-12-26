import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from solver.adaptive import GRID, decide
from solver.structure import alternative


class StructureTests(unittest.TestCase):
    @patch("solver.structure.subprocess.run")
    def test_corner(self, run):
        request = json.loads(Path("solver/structure-example.json").read_text())
        base, rows = request["base"], request["rows"]
        other = base.copy()
        other[0] = other[6] = other[12] = 1
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(other), "")
        result = decide(base, rows, "architecture")
        self.assertEqual(result["status"], "query")
        self.assertEqual(result["input"], [8, 8])
        self.assertEqual(result["predictions"], [0, 1])
        self.assertEqual(result["provisional"], base)
        self.assertEqual(result["alternative"], other)
        self.assertNotIn("weights", result)

    @patch("solver.structure.subprocess.run")
    def test_no_unsound_witness(self, run):
        expected = [0] * len(GRID)
        rows = [[0, 0, 0]]
        for data in ([0] * 15, [0] * 14 + [1], [0] * 14, [4] * 15, None):
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps(data), "")
            with self.assertRaises(ValueError):
                alternative(expected, rows)
        run.return_value = subprocess.CompletedProcess([], 0, "null\n", "")
        self.assertIsNone(alternative(expected, rows))
        run.side_effect = subprocess.TimeoutExpired("structure", 30)
        with self.assertRaises(subprocess.TimeoutExpired):
            decide([0] * 15, rows, "architecture")
