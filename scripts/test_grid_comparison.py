import json
import unittest

from solver import grid_comparison as study
from solver import threshold


class GridComparisonTests(unittest.TestCase):
    def setUp(self):
        self.records = json.loads(study.DATA.read_text())

    def test_all_records(self):
        study.claims(self.records)
        counts = [
            (len(r["threshold"]["plan"]), len(r["sets"][0])) for r in self.records
        ]
        self.assertEqual(
            counts,
            [(8, 9), (6, 9), (7, 16), (6, 15), (7, 21), (6, 18), (7, 23), (6, 20)],
        )

    def test_published_anchor(self):
        self.assertEqual(study.cuts(4), set(threshold.inequalities()))
        _, labels, _ = study.case(4, "block")
        self.assertEqual(
            {p for p, z in zip(threshold.GRID, labels) if z}, threshold.TARGET
        )
        r = self.records[2]
        self.assertEqual(r["essential"], list(range(16)))
        published = json.loads(threshold.DATA.read_text())
        self.assertEqual(
            [list(threshold.GRID[i]) for i in r["threshold"]["essential"]],
            published["essential"],
        )

    def test_checker_map(self):
        for n in study.SIDES:
            x, y = study.offsets(n)
            src = study.source(n, True).decode()
            self.assertIn(f"relu(t, i / {n} - {x}, i % {n} - {y})", src)
            self.assertIn(
                f"activate(t, (i / {n}) as i64 - {x}, (i % {n}) as i64 - {y}, 8)", src
            )
            self.assertIn(f"0 <= i < {n * n} ==> output(w, i) == c.grid[i]", src)

    def test_missing_forced_question(self):
        self.records[2]["sets"][0].pop()
        with self.assertRaisesRegex(ValueError, "invalid witness"):
            study.claims(self.records)

    def test_target_cannot_serve_as_rival(self):
        self.records[0]["rivals"][0] = study.case(3, "block")[2]
        with self.assertRaisesRegex(ValueError, "invalid witness"):
            study.claims(self.records)
