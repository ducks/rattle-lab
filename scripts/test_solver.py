import unittest
from pathlib import Path

from ollo.forward import forward
from repair.completeness import normalize
from repair.inverse import branches
from solver.compare import batches, constraint, decode, encode, label_limit
from solver.run import solve_request


class SolverTests(unittest.TestCase):
    def test_half_open_bands(self):
        for weights in [(-2, 2, -3, -3, 2), (1, -2, 3, 0, -1, -3, -2, -3, 0)]:
            for prefix, j in branches(weights, 2):
                for x, y in [(-8, 8), (0, 0), (2, -3), (7, 8)]:
                    labels = [
                        forward((*prefix[:j], k, *prefix[j + 1 :]), x, y)
                        for k in range(-3, 4)
                    ]
                    for z in {*labels, -462, 0, 462}:
                        a, l, h = constraint(normalize(prefix, j, (x, y, z)))
                        for k, label in enumerate(labels):
                            self.assertEqual(l <= a * k < h, label == z)

    def test_encoding(self):
        data, supports = encode((0,) * 5, 1, [(0, 0, 1)])
        self.assertEqual(len(data), 50)
        self.assertIsNone(decode(0, supports))
        self.assertEqual(decode(9 * 8 + 5, supports), (0, 0, 0, 0, 1))
        for invalid in [9 * 8 + 8, 9 * 8 + 4]:
            with self.assertRaises(ValueError):
                decode(invalid, supports)

    def test_extended_label_limits(self):
        self.assertEqual(
            [label_limit(w) for w in (5, 9, 13, 17, 41, 101)],
            [462, 462, 462, 615, 1533, 3828],
        )
        for width in (1, 14, 100, 105):
            with self.assertRaises(ValueError):
                label_limit(width)

    def test_batch_markers_are_local(self):
        base = (0,) * 5
        rows = [(0, 0, 1), (1, 1, 1)]
        chunks = list(batches(base, 1, rows, limit=7))
        self.assertEqual([list(index) for _, index in chunks], [[2, 5], [2, 5], [2]])
        self.assertEqual(b"".join(data for data, _ in chunks), encode(base, 1, rows)[0])
        self.assertEqual(decode(8 * 2 + 5, chunks[-1][1]), (0, 0, 0, 0, 1))
        with self.assertRaises(ValueError):
            list(batches(base, 1, rows, limit=2))

    def test_invalid_request(self):
        for rows in [[], [[9, 0, 0]], [[1, 1, 463]], [[1, 1, True]]]:
            with self.assertRaises(ValueError):
                solve_request(
                    {"base": [0] * 5, "edits": 1, "rows": rows}, Path("/unused")
                )
