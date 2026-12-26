import unittest
from itertools import permutations

from .press import BUDGET, Letter, deliver, plan


class Press(unittest.TestCase):
    seats = tuple("ABCDEF")

    def test_every_delivery(self):
        mail = [
            Letter(a, b, "Support or hold?") for a, b in permutations(self.seats, 2)
        ]
        for seed in range(100):
            p = plan(self.seats, seed)
            self.assertEqual(p, plan(reversed(self.seats), seed))
            original = next(
                m for m in mail if m.sender == p.sender and m.recipient == p.recipient
            )
            clean, copy, gap = [
                deliver(self.seats, mail, p, m) for m in ("clean", "copy", "gap")
            ]
            self.assertEqual([len(t) for t in clean.values()], [5] * 6)
            self.assertIn(("intercept", original), copy[p.observer])
            self.assertEqual(len(copy[p.observer]), 6)
            for country in self.seats:
                if country != p.observer:
                    self.assertEqual(clean[country], copy[country])
                if country != p.recipient:
                    self.assertEqual(clean[country], gap[country])
            edits = [
                letter
                for label, letter in gap[p.recipient]
                if (label, letter) not in clean[p.recipient]
            ]
            self.assertEqual(len(edits), 1)
            self.assertEqual(edits[0].sender, p.sender)
            self.assertIn("[…]", edits[0].text)
            self.assertEqual(original.text, "Support or hold?")

    def test_silence(self):
        p = plan(self.seats, 8)
        for mode in ("clean", "copy", "gap"):
            self.assertFalse(any(deliver(self.seats, [], p, mode).values()))

    def test_validation(self):
        p = plan(self.seats, 1)
        letter = Letter("A", "B", "é" * (BUDGET // 2))
        deliver(self.seats, [letter], p, "clean")
        for mail in [
            [letter, letter],
            [Letter("A", "B", letter.text + "!")],
            [Letter("X", "A", "?")],
            [Letter("A", "A", "?")],
        ]:
            with self.assertRaises(ValueError):
                deliver(self.seats, mail, p, "clean")
