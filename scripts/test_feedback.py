import json
import unittest
from pathlib import Path

from repair.agent import exact, propose
from repair.proof import claim
from repair.run import evaluate, visible


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("ollo/practice.json").read_text())
        self.base = tuple(self.case["base"])
        self.target = tuple(self.case["target"])

    def test_controls(self):
        rows = visible(self.case)
        self.assertEqual(exact(self.base, 1, rows), self.target)
        self.assertEqual(propose(self.base, 1, rows, []), self.target)
        stats, witness, _ = evaluate(self.case, self.target, rows)
        self.assertIsNone(witness)
        self.assertEqual((stats["fixed"], stats["preserved"]), (136, 153))
        wrong = (*self.base[:-1], 1)
        stats, witness, fresh = evaluate(self.case, wrong, rows)
        self.assertGreater(stats["regressed"], 0)
        self.assertEqual(witness, fresh)
        self.assertNotIn(witness[:2], [r[:2] for r in rows])

    def test_reject_invalid(self):
        for patch in [
            self.base,
            self.target[:-1],
            (*self.base[:-1], 4),
            (*self.base[:-1], True),
            (*self.target[:-1], 1),
        ]:
            with self.assertRaises(ValueError):
                claim(0, self.case, patch, None)
