import json
import signal
import unittest
from pathlib import Path
from unittest.mock import patch

from solver.hybrid import PlanningLimit, hybrid, plan, planning_clock
from solver.hybrid_report import label, validate


class HybridTests(unittest.TestCase):
    @patch("solver.hybrid.alternative", side_effect=PlanningLimit)
    def test_deadline_before_plan(self, _):
        self.assertEqual(plan([0] * 289, [1]), ("fallback", None))

    def test_deadline_during_reduction(self):
        query = {"input": [-8, -8], "alternative": [1] * 15}
        with patch(
            "solver.hybrid.alternative", side_effect=[query, None, PlanningLimit]
        ):
            self.assertEqual(plan([0] * 289, [1]), ("interrupted", [1, 0]))

    def test_outer_alarm(self):
        previous = signal.getsignal(signal.SIGALRM)
        signal.alarm(20)
        try:
            with self.assertRaises(PlanningLimit), planning_clock():
                signal.raise_signal(signal.SIGALRM)
            self.assertIs(signal.getsignal(signal.SIGALRM), previous)
            self.assertTrue(0 < signal.getitimer(signal.ITIMER_REAL)[0] <= 20)
        finally:
            signal.alarm(0)

    def test_preserves_answers(self):
        decisions = [
            {"status": "query", "input": [2, 1]},
            {"status": "repair", "weights": [0] * 15},
            {"status": "query", "input": [3, 4]},
            {"status": "keep", "weights": [0] * 15},
        ]
        with (
            patch("solver.hybrid.decide", side_effect=decisions) as step,
            patch("solver.hybrid.plan", return_value=("fallback", None)),
        ):
            hybrid([0] * 15, lambda x, y: x + y, {})
            self.assertEqual(
                step.call_args.args[1:], ([[2, 1, 3], [3, 4, 7]], "architecture")
            )

    def test_rejects_contradiction(self):
        with (
            patch(
                "solver.hybrid.decide",
                return_value={"status": "keep", "weights": [0] * 15},
            ),
            patch("solver.hybrid.plan", return_value=("interrupted", [0])),
        ):
            self.assertEqual(
                hybrid([0] * 15, lambda x, y: 1, {})["status"], "inconsistent"
            )


class HybridEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.dev = json.loads(Path("solver/hybrid-dev.json").read_text())

    def test_development_replay(self):
        runs = validate(self.dev, dev=True)
        self.assertEqual(
            [label(runs[i, "hybrid"]) for i in (4, 5, 6)],
            ["budget", "budget", "checked"],
        )
        self.assertEqual(len(runs[6, "hybrid"]["rows"]), 5)

    def test_missing_evidence(self):
        self.dev["runs"][2]["exhaustion"]["value"] = "bad"
        with self.assertRaisesRegex(ValueError, "checker mismatch"):
            validate(self.dev, dev=True)

    def test_question_omission(self):
        self.dev["runs"][2]["rows"].pop()
        with self.assertRaisesRegex(ValueError, "AnTT mismatch"):
            validate(self.dev, dev=True)

    def test_unchecked_repair(self):
        run = self.dev["runs"][2]
        run["exhaustion"] = {"status": "timeout"}
        self.assertEqual(label(run), "unchecked")

    def test_premature_cap(self):
        self.dev["runs"][0]["rows"].pop()
        with self.assertRaisesRegex(ValueError, "premature budget stop"):
            validate(self.dev, dev=True)
