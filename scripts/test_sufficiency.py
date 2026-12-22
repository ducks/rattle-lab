import unittest
from pathlib import Path

from repair.sufficiency import collision, compile_tree, project, public_pool


class SufficiencyTests(unittest.TestCase):
    def test_public_certificate(self):
        pool = public_pool()
        self.assertEqual(len(pool), 20)
        source = project(pool)
        self.assertEqual(source, Path("repair/Public.antt").read_text())
        self.assertEqual(source.count(": Agrees (recover tree"), len(pool))
        self.assertIsNone(collision(pool))

    def test_equal_behavior_can_share_a_leaf(self):
        pool = [(1, 0, 0, 0, 0), (2, 0, 0, 0, 0)]
        _, reps = compile_tree(pool, 3)
        self.assertEqual(reps[pool[1]], pool[0])
        with self.assertRaisesRegex(ValueError, "no behavioral counterexample"):
            project(pool, 0, negative=True)

    def test_invalid_inputs(self):
        pool = public_pool()
        for bad, budget in [(pool, 4), (pool, -1), ([], 0), (pool + pool, 3)]:
            with self.assertRaises(ValueError):
                compile_tree(bad, budget)
