"""Offline tests. Run with the same bAbI and PYTHONPATH settings as compare."""

import random
import unittest

from .compare import Result, report, summary
from .preparation import Team, prepare


class TestPreparation(unittest.TestCase):
    def test_isolation(self):
        class Archive:
            def __init__(self):
                self.stages = []

            def stage(self, items):
                self.stages.append({i["key"]: i["value"] for i in items})

            def text(self, k):
                assert len(self.stages) == 1
                return self.stages[0][k]

        log = Archive()
        roster = [Team("a", 0, ("a0", "a1")), Team("b", 1, ("b0", "b1"))]

        def run(teams):
            return prepare(
                teams,
                log=log,
                rng=random.Random(5),
                request=lambda key, p, *_: {"key": key, "value": p},
                decision=lambda team, ideas: " ".join(ideas),
                proposal_cap=1,
                decision_cap=1,
            )

        self.assertEqual(run(roster), ["a/lead", "b/lead"])
        self.assertEqual(log.stages[1], {"a/lead": "a0 a1", "b/lead": "b1 b0"})
        with self.assertRaises(ValueError):
            run(roster * 2)

    def test_pairing(self):
        a = Result(1, "neutral", False, False, (1,), 0, 0, 0)
        b = Result(1, "suggested", True, True, (2,), 1, 1, 1)
        for rows in [[a, a], [a, b], [a]]:
            with self.assertRaises(AssertionError):
                summary("task", "model", 1, rows)

    def test_archived(self):
        rows = report()["rows"]
        for r, expected in zip(
            rows,
            [
                (1, 11, 0, 8, 30, 35),
                (2, 12, 1, 5, 46, 45),
                (0, 11, 0, 4, 40, 46),
                (12, 11, 12, 11, 39, 37),
                (7, 10, 7, 10, 28, 30),
                (12, 9, 12, 9, 91, 87),
                (11, 12, 11, 12, 86, 89),
            ],
            strict=True,
        ):
            self.assertEqual((r["teams"], r["games"]), (12, 96))
            self.assertEqual(
                tuple(
                    r[a][k]
                    for k in ["committed", "fit", "wins"]
                    for a in ["neutral", "suggested"]
                ),
                expected,
            )
            self.assertLessEqual(r["effect"][1], 0)
            self.assertGreaterEqual(r["effect"][2], 0)
            self.assertEqual(r["neutral"]["replay"] is None, r["task"] == "maps")
