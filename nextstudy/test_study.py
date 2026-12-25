import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from coordination.tasks import game

from .collect import collect
from .evaluate import verdicts
from .plan import reserve, review_cases, schedule
from .worlds import channel, check_old, offers, radio


class Study(unittest.TestCase):
    def test_cost(self):
        jobs = schedule()
        self.assertEqual(len({j["key"] for j in jobs}), 792)
        self.assertLess(sum(map(reserve, jobs)), 22)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            first = jobs[:2]
            spend = collect(first, lambda j: ([10, 10], "demo", "stop"), p)
            self.assertEqual(collect(first, None, p), spend)
            with (
                patch("nextstudy.collect.LIMIT", spend),
                self.assertRaises(RuntimeError),
            ):
                collect(jobs, None, p)
            with self.assertRaises(TimeoutError):
                collect(jobs, lambda j: (_ for _ in ()).throw(TimeoutError()), p)
            with self.assertRaises(RuntimeError):
                collect(jobs, None, p)

    def test_old_paths(self):
        old = check_old()
        self.assertEqual([old[t]["binding_wins"] for t in ["own", "sum"]], [185, 206])
        self.assertEqual(old["own"]["binding_games"], 241)
        self.assertEqual(old["sum"]["wins"], 938)

    def test_scoring(self):
        g = game("jobs", 77)
        self.assertEqual(offers([g], [[[0, 1]], [[2, 3]]])["wins"], 0)
        self.assertEqual(offers([g], [[[0, 0]], [[0, 1]]])["invalid"], 1)
        x, y = radio(77, 32)
        p = x[:, :, 0]
        r = channel(x, y, [p, p])
        self.assertTrue(r["bits0"] <= r["bits4"] <= r["bits8"] <= r["bits15"] == 1)
        with self.assertRaises(ValueError):
            channel(x, y, [p, 1 - p])

    def test_lead(self):
        log = {
            r["key"]: {"job": r, "answer": str(best)} for r, _, best in review_cases(1)
        }
        rows = verdicts(1, log)
        self.assertEqual(len(rows), 144)
        self.assertTrue(
            all(r["correct"] and r["accepted"] == r["better"] for r in rows)
        )
