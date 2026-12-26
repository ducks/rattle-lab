"""Check exact costs against small direct searches, including losses."""

import unittest
from fractions import Fraction
from itertools import combinations

from solver.net_predict import sample_scores
from solver.net_score import curve, expected


class SavingsTests(unittest.TestCase):
    def test_all_small_families(self):
        pool = [1, 2, 4, 1 | 1 << 49, 2 | 1 << 49, 3 | 1 << 50, 4 | 1 << 50]
        for n in range(1, 8):
            for ds in combinations(pool, n):

                def optimum(point, ds=ds):
                    return min(
                        t.bit_count()
                        for t in range(8)
                        if all((point | t) & d for d in ds)
                    )

                old, suites = curve(ds)
                self.assertEqual(len(old), optimum(0))
                for j in (49, 50, 51):
                    ids = suites[j - 49]
                    self.assertEqual(ids[0], j)
                    self.assertEqual(len(ids), 1 + optimum(1 << j))
                    self.assertTrue(all(sum(1 << i for i in ids) & d for d in ds))

    def test_ties_include_loss(self):
        c = {"code": 1, "sample": {"top": [49, 50]}}
        self.assertEqual(
            expected(c, {"code": 1, "gains": [-1, 2]}, "sample"), Fraction(1, 2)
        )

    def test_sampled_triangle(self):
        ds = [(1 << 49) | x for x in (3, 5, 6)] * 150
        scores = sample_scores(ds, 123)
        self.assertEqual(scores[49:51], [16, -16])
