"""Small controls for discordance and weighted comparisons."""

import unittest
from fractions import Fraction

from solver.disagreement_score import disagreement, panel


class WarningTests(unittest.TestCase):
    def test_sign_counts(self):
        self.assertEqual(disagreement([0] * 16), 0)
        self.assertEqual(disagreement([0] * 13 + [4] * 3), 39)
        self.assertEqual(disagreement([0] * 12 + [4] * 4), 48)
        self.assertEqual(disagreement([-1] * 4 + [0] * 8 + [2] * 4), 80)
        with self.assertRaises(ValueError):
            disagreement([1])

    def test_different_targets_only(self):
        mixed = [-1] * 4 + [0] * 8 + [1] * 4
        even = [0] * 16
        a = (
            {
                "code": 1,
                "sum": 0,
                "point": 49,
                "top": [49, 50],
                "votes": [mixed, even],
                "warn": [True, False],
            },
            {"code": 1, "gains": [-1, 1]},
        )
        b = (
            {
                "code": 2,
                "sum": 0,
                "point": 49,
                "top": [49],
                "votes": [even],
                "warn": [False],
            },
            {"code": 2, "gains": [2]},
        )
        self.assertEqual(panel([a], False)["pairs"], 0)
        s = panel([a, b], False)
        self.assertEqual(s["pairs"], Fraction(1, 2))
        self.assertEqual(s["risk"], s["pairs"])
        self.assertEqual(s["mean"], Fraction(1, 4))
        self.assertEqual(s["policy"], Fraction(5, 2))
        self.assertEqual(s["random"], Fraction(3, 2))
        self.assertEqual(panel([a, b], True)["policy"], 2)
        a[0]["warn"][0] = False
        with self.assertRaises(ValueError):
            panel([a, b], True)
