import unittest

from .election import election, examples
from .pilot import CELLS, STARTS, budgets, effects, schedule


class Pilot(unittest.TestCase):
    def test_control_and_interaction(self):
        scores = {
            (prep, goal, mode): (prep == "suggested") * 4
            + (mode == "access") * (1 + 2 * (goal == "paired"))
            for prep, goal, mode in CELLS
        }
        result = effects(scores)
        self.assertEqual(result["individual"], {"access": 1, "suggestion": 4})
        self.assertEqual(result["paired"], {"access": 3, "suggestion": 4})
        self.assertEqual(result["access_difference"], 2)
        scores.popitem()
        with self.assertRaises(ValueError):
            effects(scores)

    def test_balance(self):
        plan = schedule(234)
        self.assertEqual(set(plan), set(STARTS))
        for cells in plan.values():
            self.assertCountEqual(cells, CELLS)
            self.assertEqual(len(cells), 8)
        self.assertEqual(plan, schedule(234))
        self.assertNotEqual(plan, schedule(235))
        self.assertEqual(budgets()["including_archived"], 189.60)

    def test_pair_reward(self):
        votes = examples()[0]["votes"]
        pairs = [["Russia", "England"], ["Italy", "Austria"], ["France", "Turkey"]]
        marks = {c: [9 - i] * 4 for i, c in enumerate(votes)}
        result = election(marks, votes, pairs=pairs)
        self.assertEqual(result["leaders"]["combined"], ["Russia"])
        self.assertEqual(result["winning_pairs"], [pairs[1]])
        with self.assertRaises(ValueError):
            election(marks, votes, pairs=pairs[:-1] + [pairs[0]])
