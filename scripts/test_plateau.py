import json
import unittest
from itertools import combinations, product

from solver import plateau as p
from solver.plateau_predict import neighborhood, simplest


class PlateauTests(unittest.TestCase):
    def test_onset_is_last_change(self):
        self.assertEqual(p.onset([5, 5, 4, 4]), 2)
        self.assertEqual(p.onset([5, 5, 5]), 0)
        self.assertEqual(p.onset([5, 5, 4]), 2)

    def test_order_and_encoding(self):
        for side in p.SIDES:
            axis = range(-(side // 2), side // 2 + 1)
            self.assertEqual(set(p.GRID[: side * side]), set(product(axis, repeat=2)))
        for w in p.targets():
            self.assertEqual(w, p.decode(p.encode(w)))
        with self.assertRaises(ValueError):
            p.decode(3**15)
        with self.assertRaises(ValueError):
            p.encode([2] * 15)

    def test_neighborhood_and_cover(self):
        w = p.targets()[0]
        rivals = {p.encode(v) for k in (1, 2) for v in neighborhood(w, 1, k)}
        self.assertEqual(len(rivals), 450)
        for family in combinations(range(1, 16), 4):
            suite = p.plan(simplest(family))
            self.assertTrue(all(any(d >> j & 1 for j in suite) for d in family))
            expected = min(
                i.bit_count() for i in range(16) if all(d & i for d in family)
            )
            self.assertEqual(len(suite), expected)

    def test_independent_lower_bounds(self):
        for batch, path in p.BATCHES:
            p.lower(json.loads(path.read_text()), batch)

    def test_negative_control(self):
        records = json.loads(p.DATA.read_text())
        records[0][0]["rivals"] = []
        with self.assertRaisesRegex(ValueError, "minimum gap"):
            p.lower(records, p.targets)

    def test_matched_prefix(self):
        records = json.loads(p.DATA.read_text())
        a, b = ([len(s["tests"]) for s in records[i]] for i in (10, 12))
        self.assertEqual(a[:3], b[:3])
        self.assertEqual((p.onset(a), p.onset(b)), (7, 1))

    def test_stress_sampling(self):
        def labels(w):
            return tuple(p.evaluate(w, *point) for point in p.GRID)

        old = set(map(labels, p.targets() + p.fresh()))
        new = set(map(labels, p.stress()))
        self.assertEqual(len(new), 24)
        self.assertTrue(new.isdisjoint(old))
        self.assertTrue(all(len(set(g)) > 1 for g in new))

    def test_filter_replay(self):
        from solver.plateau_transfer import accepted

        for batch, path, total in [(p.fresh, p.SECOND, 12), (p.stress, p.STRESS, 7)]:
            rows = json.loads(path.read_text())
            kept = 0
            for w, row in zip(batch(), rows, strict=True):
                hit = accepted(w, row)
                if hit:
                    kept += 1
                    j, ids = hit
                    self.assertEqual(j, p.onset([len(a["tests"]) for a in row]))
                    self.assertEqual(hit, accepted(w, row[: j + 2]))
                    self.assertTrue(all(i < p.SIDES[j] ** 2 for i in ids))
            self.assertEqual(kept, total)
