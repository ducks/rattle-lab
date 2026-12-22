import unittest
from itertools import permutations

from repair.selector import search, select


class QueryTests(unittest.TestCase):
    # Four possible functions k * relu(x) + b. At zero only b matters.
    pool = ((1, 0, 0, 0, 0), (1, 0, 0, 1, 0), (1, 0, 0, 2, 0), (1, 0, 0, 2, 1))
    grid = ((0, 0), (1, 0))

    def test_minimax_uses_predictions(self):
        for pool in permutations(self.pool):
            self.assertEqual(select(pool, self.grid, "first"), (0, 0))
            self.assertEqual(select(pool, self.grid, "minimax"), (1, 0))

    def test_target_unknown_until_reply(self):
        for label, target in enumerate(self.pool):
            agent = search(self.pool, self.grid, "minimax", False)
            self.assertEqual(next(agent), ("query", (1, 0)))
            self.assertEqual(agent.send(label), ("guess", target))
            with self.assertRaises(StopIteration):
                agent.send(False)

    def test_rejection_and_bad_label(self):
        agent = search(self.pool, self.grid, "minimax", True)
        self.assertEqual(next(agent), ("guess", self.pool[0]))
        self.assertEqual(agent.send(False), ("query", (1, 0)))
        with self.assertRaisesRegex(ValueError, "inconsistent label"):
            agent.send(0)
