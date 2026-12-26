import unittest
from itertools import permutations

from .press import Letter, deliver, plan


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

    def test_conversation(self):
        offer = Letter(
            "A",
            "B",
            "If you move to Rumania, I'll take Greece. "
            + "Will you also cover the Black Sea? " * 6,
        )
        detail = Letter("A", "B", "Can you confirm before I order?")
        reply = Letter("B", "A", "Agreed on Greece, but I can't cover the Black Sea.")
        self.assertGreater(len(offer.text.encode()), 160)
        first = deliver(self.seats, [offer, detail])
        self.assertEqual(first["B"], [("direct", offer), ("direct", detail)])
        self.assertFalse(any(first[p] for p in self.seats if p != "B"))
        self.assertEqual(deliver(self.seats, [reply])["A"], [("direct", reply)])

    def test_only_first_selected_letter_is_affected(self):
        p = plan(self.seats, 1)
        f = Letter(p.sender, p.recipient, "A first message")
        g = Letter(p.sender, p.recipient, "An amendment")
        copied = deliver(self.seats, [f, g], p, "copy")
        self.assertEqual(copied[p.observer], [("intercept", f)])
        masked = deliver(self.seats, [f, g], p, "gap")
        self.assertEqual(masked[p.recipient][1], ("direct", g))

    def test_validation(self):
        for letter in [
            Letter("A", "B", " "),
            Letter("X", "A", "?"),
            Letter("A", "A", "?"),
            Letter("A", "X", "?"),
        ]:
            with self.assertRaises(ValueError):
                deliver(self.seats, [letter])
        with self.assertRaises(ValueError):
            deliver(self.seats, [], mode="copy")
