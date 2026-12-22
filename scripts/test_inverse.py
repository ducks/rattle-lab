import unittest
from pathlib import Path

from ollo.forward import forward
from repair.family import anchor, certificate
from repair.inverse import interval, solve
from repair.inverse_proof import program
from repair.synthesis import fixture, synthesize


class InverseTests(unittest.TestCase):
    def test_preimages(self):
        # Exhaustive last-coordinate comparison is a test-only control.
        for weights in [(-2, 2, -3, -3, 2), (0, 0, 1, 0, -1, -2, 2, 3, -2)]:
            for i in range(len(weights)):
                for x in (-8, -1, 0, 3, 8):
                    for y in (-8, -2, 0, 2, 8):
                        answers = {
                            k: forward((*weights[:i], k, *weights[i + 1 :]), x, y)
                            for k in range(-3, 4)
                        }
                        for label in {*answers.values(), -1, 0, 1}:
                            lo, hi = interval(weights, i, x, y, label)
                            self.assertEqual(
                                {k for k in answers if lo <= k <= hi},
                                {k for k, v in answers.items() if v == label},
                            )

    def test_conflict_and_invalid_domain(self):
        base = fixture()["base"]
        for rows in (
            [],
            [(0, 0, 1), (0, 0, 2)],
            [(0, -9, 0)],
            [(1, 1, True)],
            [(0, 0)],
        ):
            with self.assertRaises(ValueError):
                solve(base, 2, rows)
        for budget in (0, True, 3):
            with self.assertRaises(ValueError):
                solve(base, budget, [(1, 1, 0)])

    def test_two_edits_same_unit(self):
        base = (0, 0, 0, 0, 0)
        rows = [(-1, 0, 0), (0, 0, 0), (1, 0, 9)]
        with self.assertRaises(ValueError):
            solve(base, 1, rows)
        self.assertEqual(solve(base, 2, rows).patch, (3, 0, 0, 3, 0))

    def test_public_replay(self):
        case = fixture()
        trace = synthesize(case)
        self.assertEqual(len(trace), 3)
        self.assertEqual(trace[-1][0].patch, tuple(case["target"]))
        self.assertEqual(
            program(case, trace), Path("repair/InversePublic.antt").read_text()
        )
        self.assertEqual(certificate(), Path("repair/Bias.antt").read_text())
        self.assertEqual(anchor(), (0, 2, 461))
