import hashlib
import unittest
from pathlib import Path

from solver.spikes import audit, claim, constants, witnesses


class SpikeTests(unittest.TestCase):
    def test_recorded_proof_inputs(self):
        log = Path("solver/spikes.log").read_text()
        groups = constants()
        self.assertEqual(sum(map(len, groups.values())), 17)
        self.assertEqual(set(groups), {-8, -3, -2, -1, 1, 2, 3})
        for value, ids in groups.items():
            found = witnesses(value)
            audit(value, found)
            digest = hashlib.sha256(claim(value, found.items()).encode()).hexdigest()
            self.assertIn(
                f"{value} {len(ids)} {len(found)} AnTT and core passed {digest}", log
            )
            self.assertIn(f"{value} {len(found)} exact witness edits matched", log)

    def test_missing_point(self):
        found = witnesses(-8)
        del found[8, 8]
        with self.assertRaisesRegex(ValueError, "missing distinct"):
            audit(-8, found)

    def test_duplicate_rival(self):
        found = witnesses(3)
        found[8, 8] = found[8, 7]
        with self.assertRaisesRegex(ValueError, "wrong support"):
            audit(3, found)
