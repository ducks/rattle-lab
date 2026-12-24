import json
import unittest
from pathlib import Path

from solver.adaptive import GRID, decide, outputs
from solver.challenge import pairs
from solver.refusal import CORNER, SEEDS, trials


class RefusalTests(unittest.TestCase):
    def test_pair_space(self):
        pairs_seen = {tuple(w) for w in pairs(CORNER)}
        self.assertEqual(len(pairs_seen), 3780)
        for w in pairs_seen:
            self.assertEqual(sum(a != b for a, b in zip(w, CORNER, strict=True)), 2)
        for seed in SEEDS:
            changed = {
                tuple(i for i in range(15) if target[i] != base[i])
                for target, base, _ in trials(seed)
            }
            self.assertEqual(len(changed), 105)
            self.assertTrue(all(len(indices) == 2 for indices in changed))

    def test_corner(self):
        case = json.loads(Path("solver/refusal-example.json").read_text())
        self.assertEqual(case["base"], CORNER)
        rows = case["rows"]
        self.assertEqual(decide(CORNER, [])["input"], rows[0][:2])
        self.assertEqual(decide(CORNER, rows[:1])["status"], "keep")
        self.assertEqual(
            decide(CORNER, rows[:1], "two"),
            {"status": "query", "input": [8, 8], "challenge": "two"},
        )
        self.assertEqual(decide(CORNER, rows, "two"), {"status": "inconsistent"})

    def test_three_edit_limit(self):
        target = CORNER.copy()
        target[0] = target[12] = 1
        base = CORNER.copy()
        base[6] = 0
        rows = [[-8, -8, 0], [-8, 8, 0]]
        self.assertEqual(decide(base, rows[:1], "two")["input"], [-8, 8])
        self.assertEqual(decide(base, rows, "two")["status"], "keep")
        self.assertEqual(outputs(base), (0,) * 289)
        self.assertEqual(outputs(target), (0,) * 288 + (1,))
        prefix = [[x, y, 0] for x, y in GRID[:-1]]
        self.assertEqual(decide(base, prefix, "grid")["input"], [8, 8])
        self.assertEqual(
            decide(base, [*prefix, [8, 8, 1]], "grid"), {"status": "inconsistent"}
        )
        self.assertEqual(decide(base, [*prefix, [8, 8, 0]], "grid")["status"], "keep")
