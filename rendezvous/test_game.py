import unittest

import numpy as np

from . import fixed, game, prepare
from .analyze import metrics


class Validation(unittest.TestCase):
    def test_budget(self):
        for item in (256, -1, 7.5, True, [0]):
            with self.assertRaises(ValueError):
                game.check([item], 256)
        game.check([0, 255], 256)

    def test_utility(self):
        y = np.array([[[100, 60], [80, 85]], [[10, 20], [99, 99]]])
        m = game.score(y, [np.array([0, 1]), np.array([0, 0])])
        self.assertEqual(m, {"mean": 30, "agreement": 0.5, "ceiling": 89.5})

    def test_views(self):
        x, y = game.sample(6, 7, 99)
        observed = []

        def run(code, training, rows, seed):
            role, _bits, phase = rows[0, :3]
            self.assertEqual(rows.shape, (7, 149))
            self.assertTrue(np.array_equal(rows[:, 125:], y[:, :, role]))
            self.assertTrue(np.array_equal(rows[:, 5:125], x.reshape(7, -1)))
            if phase == 0:
                self.assertFalse(rows[:, 3:5].any())
            else:
                self.assertTrue(np.all(rows[:, 3:5] == [13, 14]))
            observed.append((role, phase))
            return [13 + int(role) if not phase else 0] * 7, 0

        game.trial("", None, (x, y), 8, run)
        self.assertEqual(observed, [(0, 0), (1, 0), (0, 1), (1, 1)])

    def test_controls(self):
        x, y = game.sample(12, 100, 7)

        def run(code, training, rows, seed):
            return list(map(fixed.fit(*training), rows)), 0

        def play(bits):
            return game.trial("", (x, y), (x, y), bits, run)

        self.assertEqual(play(8)["agreement"], 1)
        self.assertGreater(play(8)["mean"], play(0)["mean"])
        s = {
            k: {"mean": v, "agreement": 1}
            for k, v in zip(
                ["0", "8", "32", "BB0", "BB8", "AB0", "AB8", "BA0", "BA8"],
                [9, 12, 13, 9, 12, 8, 10, 8, 10],
            )
        }
        self.assertEqual(metrics(s)["extra"], 1)

    def test_prompts(self):
        calls = {}

        def send(job):
            calls[tuple(job["key"].split("/")[2:])] = job["prompt"]
            return "same"

        prepare.plan(1, send)
        self.assertEqual(len(calls), 12)
        for (arm, key), prompt in calls.items():
            self.assertEqual(
                prompt.replace(prepare.HINTS[arm], ""),
                calls["neutral", key].replace(prepare.HINTS["neutral"], ""),
            )


if __name__ == "__main__":
    unittest.main()
