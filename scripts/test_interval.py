"""Independent finite controls for the two directions of interval transfer."""

import unittest
from itertools import combinations

from solver import interval as study


def opt(rivals, available, required):
    # Each rival is its set of differences from an all-zero target.
    for size in range(len(available) + 1):
        for suite in combinations(available, size):
            if all(not (r & required) or r.intersection(suite) for r in rivals):
                return size


class IntervalTests(unittest.TestCase):
    def test_missing_upper(self):
        # A rival first differs at the new point.
        a, b = {0, 1}, {0, 1, 2}
        rivals = [{0}, {1}, {2}]
        self.assertEqual(opt(rivals, a, a), 2)
        self.assertEqual(opt(rivals, b, a), 2)
        self.assertEqual(opt(rivals, b, b), 3)

    def test_missing_lower(self):
        # One new point can replace both old tests, which still suffice.
        a, b = {0, 1}, {0, 1, 2}
        rivals = [{0, 2}, {1, 2}]
        self.assertEqual(opt(rivals, a, a), 2)
        self.assertEqual(opt(rivals, a, b), 2)
        self.assertEqual(opt(rivals, b, b), 1)

    def test_first_repeat(self):
        self.assertEqual(study.first_tie([6, 4, 4, 3, 3]), 1)
        self.assertIsNone(study.first_tie([1, 2, 1]))

    def test_bad_witnesses(self):
        w = [0] * 15
        same = study.p.encode(w)
        different = study.p.encode([0] * 14 + [1])
        for code in [same, different]:
            with self.assertRaisesRegex(ValueError, "invalid endpoint"):
                study.counterexample(w, [0], str(code))
        with self.assertRaisesRegex(ValueError, "agrees throughout"):
            study.witness_cost(w, {"rivals": [same]}, 3)
        self.assertEqual(study.counterexample(w, [], str(different))["point"], [0, 0])

    def test_seven_separate_witnesses(self):
        from solver import interval_swap as swap

        p = study.p
        target = p.stress()[0]
        self.assertEqual(p.encode(target), 1745576)
        square = {(x, y) for x in range(-3, 4) for y in range(-3, 4)}
        self.assertEqual(set(p.GRID[:49]), square)
        seen = set()
        for code, hit in zip(
            swap.PACK,
            [(1, -3), (0, 0), (-1, 2), (-2, 0), (-1, -2), (0, -1), (2, -1)],
            strict=True,
        ):
            rival = p.decode(code)
            diff = {
                point
                for point in p.GRID
                if p.evaluate(target, *point) != p.evaluate(rival, *point)
            }
            self.assertIn(hit, diff & square)
            self.assertTrue(seen.isdisjoint(diff))
            seen.update(diff)
            if code == 1163394:
                self.assertEqual(diff & square, {swap.ADDED})
                self.assertEqual(
                    [p.evaluate(w, *swap.ADDED) for w in (target, rival)], [-2, -3]
                )
