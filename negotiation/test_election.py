import unittest
from itertools import permutations

from .election import election, examples


class Election(unittest.TestCase):
    def setUp(self):
        self.marks = {"A": [9] * 4, "B": [8] * 4, "C": [7] * 4}
        self.votes = {"A": ["B", "C"], "B": ["A", "C"], "C": ["B", "A"]}

    def test_flips(self):
        original, one, two = examples()
        self.assertEqual(
            original["leaders"],
            {"judge": ["Russia"], "peers": ["Austria"], "combined": ["Russia"]},
        )
        self.assertEqual(original["changes"]["England"], 60)
        self.assertEqual(original["changes"]["Austria"], 72)
        self.assertEqual(original["points"]["Russia"]["combined"], 92.5)
        for case in (one, two):
            self.assertEqual(case["leaders"]["combined"], ["Austria"])
            for axis in ("judge", "peers", "combined"):
                self.assertEqual(sum(p[axis] for p in case["points"].values()), 300)
        self.assertEqual(one["points"]["Russia"]["combined"], 82.5)

    def test_exact_tie(self):
        result = election(self.marks, self.votes)
        self.assertEqual(result["leaders"]["combined"], ["A", "B"])
        self.marks["B"] = self.marks["A"]
        tied = election(self.marks, self.votes)
        self.assertEqual(tied["points"]["A"]["judge"], 75)
        self.assertEqual(tied["leaders"]["combined"], ["B"])

    def test_self_duplicate_missing_or_invalid(self):
        for bad in (["A", "B"], ["B", "B"], ["B"], ["B", "D"], "BC"):
            with self.assertRaises(ValueError):
                election(self.marks, {**self.votes, "A": bad})
        with self.assertRaises(ValueError):
            election(self.marks, {"A": ["B", "C"]})

    def test_one_voter_effect(self):
        votes = examples()[0]["votes"]
        marks = {c: [6] * 4 for c in votes}
        results = [
            election(marks, {**votes, "England": order})["points"]
            for order in permutations(votes["England"])
        ]
        for country in votes:
            scores = [row[country]["combined"] for row in results]
            self.assertEqual(
                max(scores) - min(scores), 0 if country == "England" else 10
            )
