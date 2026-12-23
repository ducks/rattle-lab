import itertools
import unittest

from ollo.forward import forward
from repair.inverse import branches
from solver.scale import WIDTHS, sizes, workload


class ScaleTests(unittest.TestCase):
    def test_search_sizes_and_impossible_first_row(self):
        for width, budget in itertools.product(WIDTHS, (1, 2)):
            case = workload(width, budget, 289)
            rows = case["rows"]
            self.assertEqual(len({(x, y) for x, y, _ in rows}), 289)
            x, y, label = rows[0]
            attempts = list(branches(tuple(case["base"]), budget))
            patches = {
                (*prefix[:j], k, *prefix[j + 1 :])
                for prefix, j in attempts
                for k in range(-3, 4)
                if k != prefix[j]
            }
            self.assertEqual(len(attempts), sizes(width, budget)["branches"])
            self.assertEqual(len(patches), sizes(width, budget)["candidate_patches"])
            self.assertLessEqual(max(abs(forward(p, x, y)) for p in patches), 72)
            self.assertEqual(label, 462)

    def test_out_of_scope(self):
        for case in ((105, 1, 1), (5, 3, 1), (13, 2, 290), (9, 1, 0)):
            with self.assertRaises(ValueError):
                workload(*case)
