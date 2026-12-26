import json
import unittest
from itertools import combinations, product

from solver import grid_comparison as study
from solver import saturation as sat


class SaturationTests(unittest.TestCase):
    def test_fixed_targets(self):
        for kind, sides in [("block", range(3, 11)), ("center", (6, 8, 10))]:
            previous = {}
            weights = None
            for n in sides:
                grid, labels, w = study.case(n, kind)
                self.assertTrue(all(-8 <= x <= 8 and -8 <= y <= 8 for x, y in grid))
                if weights is not None:
                    self.assertEqual(weights, w)
                mapping = dict(zip(grid, labels, strict=True))
                self.assertLessEqual(previous.items(), mapping.items())
                previous, weights = mapping, w

    def test_centered_specialization(self):
        src = study.source(10, True, "center").decode()
        self.assertIn("relu(t, i / 10 - 5, i % 10 - 5)", src)
        self.assertIn("activate(t, (i / 10) as i64 - 5, (i % 10) as i64 - 5, 8)", src)
        with self.assertRaisesRegex(ValueError, "incompatible"):
            study.run_checker(8, [], ["block", "center"])

    def test_small_cover_oracle(self):
        groups = [s for k in range(1, 4) for s in combinations(range(3), k)]
        for family in product(groups, repeat=3):
            brute = min(len(s) for s in groups if all(set(s) & set(r) for r in family))
            self.assertEqual(sat.minimum(family), brute)
        self.assertEqual(sat.minimum([]), 0)

    def test_reference_counts(self):
        records = json.loads(sat.DATA.read_text())
        study.claims(records, sat.CASES, sat.summarize)
        block = [r for r in records if r["target"] == "block"]
        self.assertEqual([len(r["sets"][0]) for r in block], [25, 27, 27, 27])
        self.assertEqual([len(r["essential"]) for r in block], [22, 22, 20, 18])
        with self.assertRaisesRegex(ValueError, "record drift"):
            records[0]["side"] = 8
            study.claims(records, sat.CASES, sat.summarize)

    def test_threshold_control(self):
        for k in ("block", "center"):
            _, labels, _ = study.case(6, k)
            self.assertEqual(
                sat.threshold_control(6, k == "block"),
                len(study.thresholds(6, labels)["plan"]),
            )

    def test_transfer_uses_same_physical_tests(self):
        records = json.loads(sat.DATA.read_text())
        original = records[1]
        wide = sat.transfer(original)
        small, _, w = study.case(8, "block")
        grid, _, v = study.case(10, "wide")
        self.assertEqual(w, v)
        self.assertEqual(len(grid), 170)
        self.assertLessEqual(set(small), set(grid))
        self.assertEqual(
            [small[i] for i in original["sets"][0]], [grid[i] for i in wide["sets"][0]]
        )
        self.assertEqual(len(wide["sets"][0]), 27)
        self.assertIn(
            "0 <= i < 170 ==> output(w, i) == c.grid[i]",
            study.source(10, True, "wide").decode(),
        )
        body = study.claims([wide], [(10, "wide")], sat.summarize)
        self.assertIn("result0 : wideGrid", body)
        self.assertIn("all_below 17 (λ x.", body)
        proof = sat.packing(wide)
        self.assertEqual(proof.count("abbrev rival"), 27)
        self.assertNotEqual(proof, sat.packing(wide, duplicate=True))

    def test_corner_disagreement_expands(self):
        records = json.loads(sat.DATA.read_text())
        small, large = records[-3:-1]
        grid, labels, _ = study.case(6, "center")
        corner = next(
            w for w in small["rivals"] if study.support(grid, labels, w) == {0}
        )
        grid, labels, _ = study.case(8, "center")
        self.assertEqual(
            {grid[i] for i in study.support(grid, labels, corner)},
            {(-4, -4), (-3, -4), (-4, -3), (-3, -3)},
        )
        self.assertNotIn(grid.index((-3, -3)), large["sets"][0])
