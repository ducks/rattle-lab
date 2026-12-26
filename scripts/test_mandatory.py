import json
import unittest

from solver.adaptive import GRID, behaviors
from solver.deep import evaluate
from solver.mandatory import DATA, audit, bases


class MandatoryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(DATA.read_text())

    def test_complete_bounds(self):
        claims, jobs = audit(self.data)
        self.assertEqual((len(claims), len(jobs)), (95, 5))
        self.assertEqual(set(self.data["forced"]), {"11", "12", "28", "44"})
        self.assertEqual(GRID[self.data["point"]], (-3, 8))
        _, damaged = bases()
        self.assertEqual(len(behaviors(damaged)), 16)
        alternatives = [damaged[:7] + [k] + damaged[8:] for k in range(-2, 4)]
        self.assertEqual({evaluate(w, -3, 8) for w in alternatives}, {-1})

    def test_missing_behavior(self):
        self.data["rivals"].pop()
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_wrong_support(self):
        self.data["rivals"][0] = bases()[1]
        with self.assertRaisesRegex(ValueError, "wrong singleton"):
            audit(self.data)

    def test_unresolved_input(self):
        a, b = self.data["pair"]
        b.append(next(i for i in a if i not in b))
        with self.assertRaisesRegex(ValueError, "pair gap"):
            audit(self.data)

    def test_overlap(self):
        self.data["skip"].append(11)
        with self.assertRaisesRegex(ValueError, "pilot overlap"):
            audit(self.data)
