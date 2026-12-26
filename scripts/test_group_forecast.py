"""Independent old-grid minima and visibility checks."""

import unittest
from itertools import combinations

from solver.group_predict import group_scores, scores


class GroupTests(unittest.TestCase):
    def test_collective_overlap(self):
        x = 1 << 49
        ds = [x | 3, x | 5, x | 6]
        self.assertEqual(scores(ds)[1][49], 0)
        k, gain = group_scores(ds)
        self.assertEqual((k, gain[49], gain[50]), (2, 1, -1))

    def test_all_small_pools(self):
        x, y = 1 << 49, 1 << 50
        pool = [1, 2, x, 1 | x, 2 | x, 3 | y, 4 | x | y]
        for n in range(8):
            for ds in combinations(pool, n):

                def cost(point, ds=ds):
                    return min(
                        t.bit_count()
                        for t in range(8)
                        if all((t | point) & d for d in ds if d & 7)
                    )

                k, gains = group_scores(ds)
                self.assertEqual(k, cost(0))
                for j in (49, 50, 51):
                    self.assertEqual(gains[j], k - 1 - cost(1 << j))
