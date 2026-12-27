"""Exercise overrides, expanded ties and shared ordering."""

import unittest
from fractions import Fraction

from solver.blend_predict import OUT, select
from solver.blend_score import departures


class BlendTests(unittest.TestCase):
    def test_override(self):
        local = [2, 2, 1] + [-8] * (len(OUT) - 3)
        far = [-1, 0, 2] + [0] * (len(OUT) - 3)
        row = select(0, local, far)
        self.assertEqual(row["top"], [50])
        self.assertEqual(row["tied"], [51])
        row.update(code=1, local=local)
        result = {"code": 1, "gains": [3, 1, -1] + [0] * (len(OUT) - 3)}
        t = departures([(row, result)])
        self.assertEqual(t["forcedDelta"], -2)
        self.assertEqual(t["localOnly"], 2)
        self.assertEqual(t["mustLeave"], 1)
        far[2] = 1
        row.update(select(0, local, far))
        self.assertEqual(row["tied"], [50, 51])
        t = departures([(row, result)])
        self.assertEqual(t["mustLeave"], 0)
        self.assertEqual(t["outside"], Fraction(1, 2))
        self.assertEqual(t["otherDelta"], -1)

    def test_same_ties_same_shuffle(self):
        scores = [0] * len(OUT)
        row = select(0, scores, scores)
        self.assertEqual(row["top"], row["tied"])
        self.assertEqual(row["point"], row["pick"])
        with self.assertRaisesRegex(ValueError, "shorter"):
            select(0, scores, scores[:-1])
