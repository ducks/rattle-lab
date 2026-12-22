import unittest
from pathlib import Path

from repair.depth import certificate, plan
from repair.sufficiency import public_pool


class DepthTests(unittest.TestCase):
    def test_zero_for_equivalent_networks(self):
        a = (1, 0, 0, 0, 0)
        b = (2, 0, 0, 0, 0)
        body, depth, _, pairs = certificate([a, b])
        self.assertEqual((depth, pairs), (0, 0))
        self.assertIn("Tree = Net", body)

    def test_one_for_distinct_constants(self):
        pool = [(1, 0, 0, 0, k) for k in range(3)]
        body, depth, _, pairs = certificate(pool)
        self.assertEqual((depth, pairs), (1, 1))
        self.assertIn("Tree = Step (Net)", body)
        self.assertIn("different0", body)

    def test_two_and_lower_bound(self):
        body, depth, roots, pairs = certificate(public_pool())
        self.assertEqual(depth, 2)
        self.assertGreater(roots, 0)
        self.assertGreater(pairs, 0)
        self.assertIn("blocked = refl", body)
        self.assertEqual(body, Path("repair/DepthPublic.antt").read_text())

    def test_no_candidate(self):
        with self.assertRaises(ValueError):
            plan([])
