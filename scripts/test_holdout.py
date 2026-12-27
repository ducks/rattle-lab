"""Check sampling separation, majority decisions and paired weighting."""

import unittest
from fractions import Fraction

from solver.holdout_predict import holdout
from solver.holdout_score import panel, risk


class HoldoutTests(unittest.TestCase):
    def test_sample(self):
        w = [1, 0, -1] * 5
        sample = holdout(w, 0)
        self.assertEqual(len(set(map(tuple, sample))), 900)
        for v in sample:
            self.assertEqual(sum(x != y for x, y in zip(v, w, strict=True)), 3)

    def test_weighting(self):
        warn = [-1, -1, -1, 5]
        ask = [-1, -1, 0, 0]
        a = (
            {
                "code": 1,
                "point": 49,
                "top": [49, 50],
                "sum": 0,
                "votes": [[0] * 16] * 2,
                "far": [warn, ask],
            },
            {"code": 1, "gains": [-1, 2]},
        )
        b = (
            {
                "code": 2,
                "point": 49,
                "top": [49],
                "sum": 0,
                "votes": [[0] * 16],
                "far": [ask],
            },
            {"code": 2, "gains": [1]},
        )
        self.assertEqual(panel([a], False)["pairs"], 0)
        t = panel([a, b], False)
        self.assertEqual(t["pairs"], Fraction(1, 2))
        self.assertEqual(t["holdout"], t["pairs"])
        self.assertEqual(t["spread"], Fraction(1, 4))
        self.assertEqual(t["avoided"], Fraction(1, 2))
        self.assertEqual(t["policy"], 2)
        self.assertEqual(t["random"], Fraction(9, 8))
        self.assertEqual(panel([a, b], True)["policy"], 1)
        a[0]["sum"] = 1
        with self.assertRaisesRegex(ValueError, "local sum drift"):
            panel([a, b], True)

    def test_missing_vote(self):
        with self.assertRaisesRegex(ValueError, "expected four holdout votes"):
            risk([-1] * 3)
