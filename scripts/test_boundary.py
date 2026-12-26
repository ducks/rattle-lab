"""Check both search steps against direct subset enumeration."""

import unittest
from itertools import combinations

from solver.boundary import complete, starts


class BoundaryTests(unittest.TestCase):
    def test_small_families(self):
        for size in range(1, 8):
            for ds in combinations(range(1, 8), size):
                valid = {s for s in range(8) if all(s & d for d in ds)}
                k = min(s.bit_count() for s in valid)
                options = list(starts(ds, k))
                self.assertCountEqual(options, [s for s in valid if s.bit_count() == k])
                for kept in set(range(8)) - valid:
                    for allowed in range(8):
                        if allowed & kept:
                            continue
                        for count in (1, 2):
                            answers = {
                                s
                                for s in valid
                                if s & kept == kept
                                and s & ~(allowed | kept) == 0
                                and (s ^ kept).bit_count() == count
                            }
                            hit = complete(ds, kept, count, allowed)
                            self.assertIn(hit, answers or {None})

    def test_outside_can_be_cheaper(self):
        # Old inputs distinguish one rival each. New input hits both.
        self.assertCountEqual(starts([1, 2], 2), [3])
        self.assertEqual(complete([5, 6], 0, 1, 4), 4)
        self.assertIsNone(complete([5, 6], 0, 1, 3))
