"""Boundary, tie and matched random routing controls."""

import unittest
from fractions import Fraction

from solver.switch_predict import branch
from solver.switch_score import panel


class SwitchTests(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(
            [branch(n) for n in (-1, 0, 1, 2)], ["single", "single", "group", "group"]
        )

    def test_routing(self):
        def case(gain):
            return {
                "code": 1,
                "branch": branch(gain),
                "group": {"peak": gain, "point": 49, "top": [49, 50]},
                "single": {"point": 51, "top": [51]},
                "pair": {"point": 50, "top": [50]},
            }

        rows = [{"code": 1, "winning_ids": [49]}, {"code": 1, "winning_ids": [51]}]
        choices = [case(1), case(0)]
        self.assertEqual(
            panel(choices, rows),
            [
                2,
                1,
                Fraction(3, 2),
                Fraction(1, 2),
                0,
                1,
                Fraction(1, 120),
                Fraction(3, 4),
                2,
                1,
                0,
                1,
            ],
        )
        choices[1]["branch"] = "group"
        with self.assertRaises(ValueError):
            panel(choices, rows)
