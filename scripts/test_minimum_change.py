"""Small exhaustive controls for the lexicographic cover solver."""

import unittest
from itertools import combinations

from solver.minimum_change import cover


class MinimumChangeTests(unittest.TestCase):
    def test_must_replace(self):
        # The old pair covers both rivals. Only a new point covers both alone.
        self.assertEqual(cover([5, 6], {0, 1}), (1, 1, (2,)))
        self.assertEqual(cover([3], {1}), (1, 0, (1,)))
        with self.assertRaises(ValueError):
            cover([0], set())

    def test_all_three_point_families(self):
        for size in range(8):
            for rivals in combinations(range(1, 8), size):
                valid = [mask for mask in range(8) if all(mask & d for d in rivals)]
                for old in range(8):
                    expected = min(
                        (s.bit_count(), (s & ~old).bit_count()) for s in valid
                    )
                    n, cost, ids = cover(rivals, {j for j in range(3) if old >> j & 1})
                    self.assertEqual((n, cost), expected)
                    self.assertEqual(len(set(ids)), n)
                    self.assertIn(sum(1 << i for i in ids), valid)
                    self.assertEqual(sum(not (old >> i & 1) for i in ids), cost)
