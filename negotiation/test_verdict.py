import unittest

from .verdict import EXAMPLES, sensitivity, tally


class Verdict(unittest.TestCase):
    def test_examples(self):
        marks, winners = tally(EXAMPLES)
        self.assertEqual(marks, {"Treaty": 7.95, "Breakout": 7.4, "Evacuation": 7.5})
        self.assertEqual(winners, ["Treaty"])
        self.assertEqual(tally(EXAMPLES, (40, 30, 10, 20))[1], ["Breakout"])
        self.assertEqual(tally(EXAMPLES, (10, 20, 30, 40))[1], ["Evacuation"])
        counts = sensitivity(EXAMPLES)
        self.assertEqual(counts.total(), 231)
        self.assertEqual([counts[(k,)] for k in EXAMPLES], [130, 37, 49])

    def test_order_and_ties(self):
        tied = {"B": (3, 6, 7, 9), "A": (3, 7, 6, 9)}
        self.assertEqual(tally(tied)[1], ["A", "B"])
        self.assertEqual(tally(tied), tally(dict(reversed(tied.items()))))

    def test_incomplete_and_invalid_marks(self):
        for bad in ((7, 8, 9), (10, 10, 10, 11), (1, 1, 0, 1), (1, 1, True, 1)):
            with self.assertRaises(ValueError):
                tally({**EXAMPLES, "D": bad})
        with self.assertRaises(ValueError):
            tally(EXAMPLES, (25, 25, 25, 24))
