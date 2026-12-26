import json
import unittest
from collections import Counter
from pathlib import Path

from solver.adaptive import GRID, behaviors, decide, outputs, regression
from solver.adaptive_trials import query
from solver.certificate import claim
from solver.deep import VALLEY, candidates, evaluate, trials


class AdaptiveTests(unittest.TestCase):
    def test_minimax_and_stop(self):
        case = json.loads(Path("solver/adaptive-example.json").read_text())
        base, rows = case["base"], case["rows"]
        pool = set(behaviors(base))
        for i, (x, y, z) in enumerate(rows):
            response = decide(base, rows[:i])
            self.assertEqual(response["status"], "query")
            self.assertNotIn("weights", response)
            scores = [
                max(Counter(values).values()) for values in zip(*pool, strict=True)
            ]
            self.assertEqual(response["input"], [x, y])
            self.assertEqual(GRID[scores.index(min(scores))], (x, y))
            self.assertEqual(response["worst_remaining"], min(scores))
            self.assertLess(min(scores), len(pool))
            pool = {row for row in pool if row[GRID.index((x, y))] == z}
        self.assertEqual(len(pool), 1)
        answer = decide(base, rows)
        self.assertEqual(answer, {"status": "repair", "weights": [1, *base[1:]]})
        self.assertEqual(pool, {outputs(answer["weights"])})

    def test_group_and_keep(self):
        base = [0] * 15
        self.assertEqual(len(behaviors(base)), 7)
        self.assertEqual(decide(base, [[1, 1, 0]]), {"status": "keep", "weights": base})
        self.assertEqual(decide(base, [[1, 1, 4]]), {"status": "inconsistent"})

    def test_reject(self):
        for bad in (
            [[0, 0, False]],
            [[0, 0, 0], [0, 0, 1]],
            [[9, 0, 0]],
            [[0, 0, 1858]],
        ):
            with self.assertRaises(ValueError):
                decide(VALLEY, bad)
        with self.assertRaises(ValueError):
            decide([0] * 14, [])
        with self.assertRaises(ValueError):
            claim(VALLEY, [], [0] * 15)

    def test_regression(self):
        self.assertEqual(regression(), [[-8, 5, -5], [-8, 4, -2]])

    def test_longest_transcript(self):
        case = json.loads(Path("solver/adaptive.json").read_text())["hardest"]
        target, base, _ = list(trials(case["seed"]))[case["trial"]]
        patch, rows = query(behaviors(base), lambda x, y: evaluate(target, x, y))
        self.assertEqual(rows, case["rows"])
        self.assertEqual(outputs(patch), outputs(target))
        for _, w in candidates(base):
            if all(evaluate(w, x, y) == z for x, y, z in rows):
                self.assertEqual(outputs(w), outputs(patch))
        self.assertEqual(decide(base, rows[:-1])["status"], "query")
