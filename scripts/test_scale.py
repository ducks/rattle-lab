import itertools
import unittest

from ollo.forward import forward
from repair.inverse import branches
from solver.heldout import assess, fixture
from solver.scale import WIDTHS, scenario, sizes, workload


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

    def test_thousand_workload(self):
        self.assertEqual(
            sizes(1001, 2), {"branches": 3004001, "candidate_patches": 18024006}
        )
        request, answer = scenario(1001, 2, 289, "last")
        self.assertEqual(request["rows"][-1], [8, 8, 38253])
        self.assertEqual(answer["changed"], [999, 1000])
        self.assertEqual(request["base"][:-2], answer["patch"][:-2])
        with self.assertRaises(ValueError):
            workload(1005, 1, 1)

    def test_heldout(self):
        target, request = fixture()
        answer = {
            "status": "fits_observations",
            "observations": 17,
            "changed": [817, 995],
            "patch": target,
        }
        report = assess(target, request, answer)
        self.assertEqual(report["held_out"], 272)
        self.assertGreater(report["errors_before"], 0)
        self.assertEqual(report["errors_after"], 0)
        wrong = target.copy()
        wrong[995] = -2
        with self.assertRaises(ValueError):
            assess(target, request, {**answer, "patch": wrong})

    def test_paired_cases(self):
        for kind in ("first", "last"):
            request, answer = scenario(101, 2, 289, kind)
            changes = [
                i
                for i, (a, b) in enumerate(
                    zip(request["base"], answer["patch"], strict=True)
                )
                if a != b
            ]
            self.assertEqual(changes, answer["changed"])
            for x, y, label in request["rows"]:
                self.assertEqual(forward(answer["patch"], x, y), label)
        with self.assertRaises(ValueError):
            scenario(101, 2, 1, "last")

    def test_out_of_scope(self):
        for case in ((105, 1, 1), (5, 3, 1), (13, 2, 290), (9, 1, 0)):
            with self.assertRaises(ValueError):
                workload(*case)
