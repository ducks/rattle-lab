"""Controls for paired selection, residual ties and signed gains."""

import random
import unittest
from fractions import Fraction

from solver.tiebreak_predict import OUT, select
from solver.tiebreak_score import panel


class TiebreakTests(unittest.TestCase):
    def test_signed_secondary_and_common_order(self):
        order = list(OUT)
        random.Random(2026141100).shuffle(order)
        a, b, c = order[:3]
        row = {
            "point": a,
            "top": [c, b, a],
            "far": [[0, 0, 0, 1], [-1, 2, 0, 0], [0] * 4],
        }
        self.assertEqual(select(0, row), ([c, b], b))
        row["far"] = [[0] * 4] * 3
        self.assertEqual(select(0, row), ([c, b, a], a))
        row["point"] = c
        with self.assertRaisesRegex(ValueError, "baseline shuffle mismatch"):
            select(0, row)
        row["far"][0] = [1]
        with self.assertRaisesRegex(ValueError, "expected four three-edit votes"):
            select(0, row)

    def test_average_within_target(self):
        a = (
            {"code": 1, "top": [49, 50, 51], "tied": [49, 50], "point": 51, "pick": 49},
            {"code": 1, "gains": [-1, 3, 0, 4]},
        )
        b = (
            {"code": 2, "top": [49], "tied": [49], "point": 49, "pick": 49},
            {"code": 2, "gains": [-1]},
        )
        t = panel([a, b], False)
        self.assertEqual(t["delta"], Fraction(1, 3))
        self.assertEqual(t["refined"], 0)
        self.assertEqual(t["bestLocal"], 2)
        self.assertEqual(t["bestAny"], 3)
        self.assertEqual((t["wins"], t["ties"], t["losses"]), (1, 1, 0))
        self.assertEqual(panel([a, b], True)["delta"], -1)
        a[1]["code"] = 3
        with self.assertRaisesRegex(ValueError, "target mismatch"):
            panel([a], False)
