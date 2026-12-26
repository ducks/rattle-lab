import json
import unittest

from solver.questions import cover
from solver.threshold import DATA, GRID, TARGET, feasible, mask, reproduce


class ThresholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.half, cls.pairs = reproduce()

    def test_example_five(self):
        self.assertEqual(self.result, json.loads(DATA.read_text()))
        essential = {(0, 3), (1, 1), (1, 2), (2, 1), (2, 2), (3, 3)}
        self.assertEqual(set(map(tuple, self.result["essential"])), essential)
        self.assertIn([[1, 2], [2, 2]], self.result["survivors"])
        self.assertEqual(
            [set(map(tuple, s)) for s in self.result["minimal"]],
            [essential | {(1, 3)}, essential | {(2, 3)}],
        )
        self.assertEqual(
            (len(self.half), len(self.pairs), len(self.result["survivors"])),
            (174, 1620, 12),
        )

    def test_integer_witnesses(self):
        for witness in self.result["examples"]:
            a, b = witness["inequalities"]
            actual = [
                [x, y] for x, y in GRID if all(u * x + v * y <= c for u, v, c in (a, b))
            ]
            self.assertEqual(actual, witness["positive"])

    def test_original_lab_planner(self):
        target = mask(TARGET)
        conflicts = sorted(
            [
                frozenset(i for i in range(16) if (rival ^ target) >> i & 1)
                for rival in self.pairs
                if rival != target
            ],
            key=len,
        )
        self.assertIsNone(cover(conflicts, 6))
        answer = cover(conflicts, 7)
        self.assertIn([list(GRID[i]) for i in sorted(answer)], self.result["minimal"])

    def test_exact_separation(self):
        self.assertTrue(feasible(0))
        self.assertTrue(feasible(mask(GRID)))
        self.assertTrue(feasible(mask(p for p in GRID if p[1] >= 2)))
        self.assertFalse(feasible(mask({(0, 0), (2, 0)})))
        self.assertFalse(feasible(mask(TARGET)))
