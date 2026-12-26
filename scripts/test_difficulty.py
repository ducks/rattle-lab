import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from solver.adaptive import GRID
from solver.difficulty import opening, predict
from solver.difficulty_pair import constant_claim
from solver.difficulty_report import paired_example, rates, score, validate
from solver.pilot_report import grid


class DifficultyTests(unittest.TestCase):
    def test_thresholds(self):
        for mode, count, warn in [(145, 10, True), (144, 10, False), (145, 11, False)]:
            values = [0] * mode + [1 + i % (count - 1) for i in range(len(GRID) - mode)]
            with patch("solver.difficulty.outputs", return_value=values):
                self.assertEqual(
                    predict([0] * 15), {"distinct": count, "modal": mode, "warn": warn}
                )

    def test_wrong_or_timeout_is_unknown(self):
        cases = [
            {"status": "timeout"},
            {"status": "repair", "patch": [0] * 15, "wrong_inputs": 1},
        ]
        self.assertEqual(score(cases, "primary"), {"unknown": 2})

    def test_two_originals(self):
        other = paired_example()
        first = json.loads(Path("solver/hybrid.json").read_text())["runs"]
        example = next(r for r in first if r["case"] == 82 and r["method"] == "hybrid")
        base = example["base"]
        fingerprints = []
        for w in (example["target"], other):
            truth = grid(w)
            fingerprints.append(opening(base, lambda x, y, t=truth: t[x, y]))
        a, b = fingerprints
        self.assertEqual(a["prefix"][:2], b["prefix"][:2])
        self.assertEqual(a["prefix"][2], [0, 1, 5])
        self.assertEqual(b["prefix"][2], [0, 1, -1])
        self.assertFalse(a["prediction"]["warn"])
        self.assertTrue(b["prediction"]["warn"])
        digest = hashlib.sha256(constant_claim(other).encode()).hexdigest()
        self.assertIn(digest, Path("solver/difficulty-pair.log").read_text())

    def test_mutated_prediction(self):
        data = json.loads(Path("solver/difficulty.json").read_text())
        entry = data["runs"][0]["before"]
        entry["warn"] = not entry["warn"]
        with self.assertRaisesRegex(ValueError, "changed pre-query forecast"):
            validate(data)

    def test_no_warning_baseline(self):
        self.assertEqual(
            rates(Counter(clear=3, missed=1)),
            {"precision": None, "recall": 0, "risk_when_clear": 0.25},
        )

    def test_changed_opening(self):
        data = json.loads(Path("solver/difficulty.json").read_text())
        data["runs"][0]["opening"]["prefix"][0][2] += 1
        with self.assertRaisesRegex(ValueError, "changed opening forecast"):
            validate(data)
