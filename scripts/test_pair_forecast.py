"""Tiny independent controls for visibility, pair counts and savings."""

import unittest
from itertools import combinations

from solver.pair_predict import scores
from solver.pair_score import eligible, pair_counts, savings


class PairForecastTests(unittest.TestCase):
    def test_separate_visibility(self):
        x = 1 << 49
        visible = [1 | x, 2 | x]
        self.assertEqual(eligible(visible, [x]), [])
        self.assertEqual(savings(visible), (2, [49]))
        self.assertEqual(pair_counts(visible)[49], 1)
        # A different pair can leave both old questions mandatory.
        self.assertEqual(savings(visible + [1 | 4, 2 | 8]), (2, []))

    def test_small_pools(self):
        pool = [1, 2, 4, 1 | 1 << 49, 2 | 1 << 49, 3 | 1 << 50, 4 | 1 << 49 | 1 << 50]
        for n in range(1, len(pool) + 1):
            for ds in combinations(pool, n):
                self.assertEqual(pair_counts(ds), scores(ds)[1])

                def cost(x, ds=ds):
                    return min(
                        t.bit_count() for t in range(8) if all((x | t) & d for d in ds)
                    )

                k = cost(0)
                self.assertEqual(
                    savings(ds), (k, [i for i in (49, 50) if cost(1 << i) + 1 < k])
                )
