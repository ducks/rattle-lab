import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from solver.adaptive import check_result, decide, outputs
from solver.exhaustion import RUST, SHA, SOURCE, VERSION, digest, payload, verdict


class ExhaustionTests(unittest.TestCase):
    def test_evidence_identity(self):
        manifest = json.loads(Path("solver/exhaustion-manifest.json").read_text())
        prop = manifest["properties"][0]
        log = Path("solver", prop["checker_log"]).read_text()
        self.assertIn(f"Verus {VERSION} {SHA}", log)
        self.assertEqual(manifest["version"], VERSION)
        self.assertEqual(manifest["archive_sha256"], SHA)
        self.assertEqual(manifest["rust"], RUST)
        self.assertIn(f"Rust {RUST}", log)
        self.assertEqual(manifest["source_sha256"], digest(SOURCE.read_bytes()))
        self.assertIn(manifest["source_sha256"], log)
        self.assertIn("verification results:: 43 verified, 0 errors", log)
        self.assertEqual(log.count("exhausted True"), 9)
        self.assertEqual(log.count("exhausted False"), 6)
        self.assertEqual(log.count("error:"), 7)

    def test_binding(self):
        case = json.loads(Path("solver/exhaustion-example.json").read_text())
        base, rows = case["base"], case["rows"]
        proposal = decide(base, rows)["weights"]
        data = list(map(int, payload(proposal, rows).split()))
        self.assertEqual(data[:15], proposal)
        self.assertEqual(tuple(data[15:304]), outputs(proposal))
        self.assertEqual(
            data[304:], [v for x, y, z in rows for v in (17 * (x + 8) + y + 8, z)]
        )
        with self.assertRaises(ValueError):
            payload(proposal, [])

    @patch("solver.exhaustion.subprocess.run")
    def test_transport(self, run):
        for answer in (b"", b"true", b"true\nfalse\n", b"unknown\n"):
            run.return_value = subprocess.CompletedProcess([], 0, answer, b"")
            with self.assertRaises(ValueError):
                verdict("checker", b"")
        run.return_value = subprocess.CompletedProcess([], 0, b"false\n", b"")
        self.assertFalse(verdict("checker", b""))
        run.side_effect = subprocess.TimeoutExpired("checker", 60)
        with self.assertRaises(subprocess.TimeoutExpired):
            verdict("checker", b"")

    @patch("solver.certificate.certify", return_value="test-only")
    @patch("solver.structure.alternative", return_value=None)
    @patch("solver.exhaustion.certify_architecture")
    def test_fast_miss_cannot_bypass_check(self, checker, _fast, _model):
        req = json.loads(Path("solver/structure-example.json").read_text())
        base, rows = req["base"], req["rows"]
        answer = decide(base, rows, "architecture")
        self.assertEqual(answer["status"], "keep")
        checker.side_effect = ValueError("refused")
        with self.assertRaisesRegex(ValueError, "refused"):
            check_result(base, rows, "architecture", answer)
        checker.assert_called_once_with(base, rows)
        self.assertNotIn("checked_project_sha256", answer)
