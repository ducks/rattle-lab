"""Controls for separate random streams and paired sensitivity."""

import unittest
from fractions import Fraction

from solver.replication_predict import SIZE, index, original
from solver.replication_score import sensitivity, summary


class ReplicationTests(unittest.TestCase):
    def test_seed_separation(self):
        previous = range(2 * original.SIZE)
        indices = [*previous, *map(index, range(2 * SIZE))]
        seeds = [i + shift for i in indices for shift in (0, 100, 200)]
        self.assertEqual(len(seeds), len(set(seeds)))
        self.assertEqual(index(95), 1095)
        self.assertEqual(index(96), 2000)

    def test_remove_one_largest_change(self):
        def case(gains):
            c = {"code": 1, "top": [49, 50], "tied": [49]}
            return c, {"code": 1, "gains": gains}

        rows = [case([0, 1]), case([1, -1]), case([2, 0])]
        self.assertEqual(sensitivity(rows), (1, 1, Fraction(1, 2)))
        with self.assertRaisesRegex(ValueError, "missing replication targets"):
            summary([], [])
