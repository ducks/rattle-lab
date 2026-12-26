"""Check the threshold and the price of rejected opportunities."""

import unittest
from fractions import Fraction

from solver.abstain_predict import decisions
from solver.abstain_score import metrics


class AbstentionTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertFalse(any(decisions(-1).values()))
        self.assertEqual(
            decisions(0), {"positive": False, "nonnegative": True, "quarter": False}
        )
        self.assertTrue(decisions(1)["positive"])
        self.assertFalse(decisions(3)["quarter"])
        self.assertTrue(all(decisions(4).values()))

    def test_opposite_ties(self):
        def case(total, gains):
            return (
                {
                    "code": 7,
                    "point": 49,
                    "top": [49, 50],
                    "sum": total,
                    "buy": decisions(total),
                },
                {"code": 7, "gains": gains},
            )

        rows = [case(0, [-1, 2]), case(1, [3, -1])]
        self.assertEqual(metrics(rows, "positive", True), (1, 3, 2, 1, 1, 0, 0, 3))
        self.assertEqual(
            metrics(rows, "positive", False),
            (
                1,
                1,
                Fraction(3, 2),
                Fraction(3, 4),
                Fraction(1, 2),
                Fraction(1, 2),
                1,
                Fraction(5, 2),
            ),
        )
        rows[0][0]["buy"]["positive"] = True
        with self.assertRaises(ValueError):
            metrics(rows, "positive", False)
