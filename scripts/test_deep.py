import json
import unittest
from collections import Counter
from pathlib import Path

from solver.deep import VALLEY, candidates, evaluate, trials


class DeepTests(unittest.TestCase):
    def test_gap(self):
        edits = list(candidates(VALLEY))
        self.assertEqual(len({tuple(w) for _, w in edits}), 90)
        self.assertEqual(
            [
                w[0]
                for code, w in edits
                if code["index"] == 0 and evaluate(w, 1, 0) == 1
            ],
            [-1, 1],
        )
        self.assertEqual(evaluate([0, *VALLEY[1:]], 1, 0), 0)

    def test_endpoints(self):
        for sign in (-1, 1):
            self.assertEqual(evaluate([3] * 12 + [3 * sign] * 3, 8, 8), 1857 * sign)

    def test_sampling(self):
        changes = Counter()
        for target, base, points in trials():
            changed = [i for i in range(15) if base[i] != target[i]]
            self.assertEqual(len(changed), 1)
            changes[changed[0]] += 1
            self.assertEqual(len(set(points)), 289)
        self.assertEqual(changes, Counter({i: 20 for i in range(15)}))

    def test_regression(self):
        case = json.loads(Path("solver/deep.json").read_text())["regression"]
        target, base, points = list(trials())[case["trial"]]
        self.assertEqual(case["base"], base)
        self.assertEqual(
            case["rows"], [[x, y, evaluate(target, x, y)] for x, y in points[:17]]
        )
        self.assertTrue(
            all(evaluate(target, x, y) == evaluate(base, x, y) for x, y in points)
        )
        patch = next(
            w
            for _, w in candidates(base)
            if all(evaluate(w, x, y) == z for x, y, z in case["rows"])
        )
        self.assertEqual(patch, case["patch"])
        x, y, before, after = case["witness"]
        self.assertIn((x, y), points[17:])
        self.assertEqual([evaluate(base, x, y), evaluate(patch, x, y)], [before, after])
        self.assertNotEqual(before, after)
