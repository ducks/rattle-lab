import hashlib
import json
import unittest
from pathlib import Path

from repair.completeness import THEORY, differential, examples, normalize, value
from repair.inverse import branches


class CompleteTests(unittest.TestCase):
    def test_generated_project(self):
        recorded = json.loads(Path("repair/completeness.json").read_text())
        project = THEORY.read_text() + examples()
        self.assertEqual(
            hashlib.sha256(project.encode()).hexdigest(), recorded["project_sha256"]
        )
        self.assertEqual(project.count(" : all_below 7 (λ k. sameBit"), 225)
        self.assertEqual(recorded["checked_intervals"], 225)

    def test_branch_coverage(self):
        for n in (5, 9, 13):
            base = tuple(i % 7 - 3 for i in range(n))
            for budget in (1, 2):
                edits = set()
                for prefix, j in branches(base, budget):
                    for k in range(-3, 4):
                        if k == base[j]:
                            continue
                        patch = (*prefix[:j], k, *prefix[j + 1 :])
                        self.assertTrue(
                            1 <= sum(a != b for a, b in zip(base, patch)) <= budget
                        )
                        self.assertNotIn(patch, edits)
                        edits.add(patch)
                self.assertEqual(
                    len(edits), 6 * n + (18 * n * (n - 1) if budget == 2 else 0)
                )

    def test_inconsistent_and_budget(self):
        zero = (0,) * 5
        rows = [(-1, 0, 0), (0, 0, 0), (1, 0, 9)]
        self.assertEqual(differential(zero, 1, rows)["impossible"], 1)
        self.assertEqual(differential(zero, 2, rows)["solved"], 1)
        self.assertEqual(differential(zero, 2, [(0, 0, 0), (0, 0, 1)])["impossible"], 1)

    def test_shift_extremes(self):
        for sign in (-1, 1):
            base = (3, 3, 3, 3 * sign) * 3 + (3 * sign,)
            row = (8, 8, 462 * sign)
            for j in range(len(base)):
                section = normalize(base, j, row)
                self.assertEqual(value(section, base[j] + 3), 462 + row[2])
            self.assertEqual(differential(base, 2, [row])["impossible"], 1)
