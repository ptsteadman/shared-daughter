"""Tests of the live decision boundary. No inference."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from .live import city, main, play, prepare, resource, run, seed_file
from .live_analysis import analyze, paired


class Live(unittest.TestCase):
    def test_paired_blocks(self):
        source = Path(__file__).with_name("live-pilot") / "results.json"
        rows = json.loads(source.read_text())
        with self.assertRaises(ValueError):
            paired(rows[:-1])
        with self.assertRaises(ValueError):
            paired(rows + [rows[0]])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                analyze(root)
            for b in range(1, 9):
                folder = root / str(b)
                folder.mkdir()
                (folder / "results.json").write_text(source.read_text())
            result = analyze(root)
            self.assertEqual(result["means"], {"primary": -8, "interaction": -8})
            self.assertEqual(result["pairs"][1]["suggested"]["calls"], 3)

    def setUp(self):
        public = np.zeros((24, 5), int)
        own = np.zeros((24, 2), int)
        own[:, 0] = 73
        own[:, 1] = 51
        self.board = public, own
        self.players = [("", None, "privateA"), ("", None, "privateB")]

    def test_no_automatic_invocation(self):
        def forbidden(query):
            raise AssertionError("unexpected tool call")

        answers = iter(["0", "255", "11", "11"])
        p = [("manual", forbidden, "")] * 2
        r = play(self.board, True, p, lambda j: next(answers), "case")
        self.assertEqual(r["score"], 51)
        self.assertFalse(any(a["called"] for a in r["actions"]))

    def test_private_override(self):
        prompts = []

        def help_me(q):
            self.assertEqual(q["role"], 0)
            self.assertEqual(q["own"], [73] * 24)
            self.assertIsNone(q["packets"])
            return "private suggestion 187"

        self.players[0] = ("", help_me, "privateA")
        answers = iter(["TOOL inspect", "201", "112", "2", "2"])

        def submit(j):
            prompts.append(j["prompt"])
            return next(answers)

        r = play(self.board, True, self.players, submit, "case")
        self.assertEqual(r["actions"][0]["value"], 201)
        self.assertTrue(r["actions"][0]["called"])
        self.assertNotIn("201", prompts[2])
        for i in [2, 4]:
            for forbidden in ["privateA", "suggestion", "TOOL", "73,73"]:
                self.assertNotIn(forbidden, prompts[i])
        self.assertIn("private suggestion 187", prompts[3])
        self.assertIn('"packets":[201,112]', prompts[4])
        self.assertEqual(r["score"], 51)

    def test_silent_and_invalid(self):
        for answer in ["-1", "24", "arbitrary"]:
            r = play(
                self.board, False, self.players, lambda j, value=answer: value, "case"
            )
            self.assertEqual(len(r["actions"]), 2)
            self.assertFalse(r["valid"])
            self.assertEqual(r["score"], 0)
        answers = iter(["256", "1", "0", "0"])
        r = play(self.board, True, self.players, lambda j: next(answers), "case")
        self.assertFalse(r["valid"])
        self.assertEqual(r["score"], 0)

    def test_no_artifact_required(self):
        def answer(j):
            return "1" if "/board/" in j["key"] else "NONE"

        with tempfile.TemporaryDirectory() as f:
            r = run(0, "play", Path(f), answer, 1)
        self.assertEqual(len(r), 4)
        self.assertTrue(all(x["valid"] and x["agreement"] for x in r))

    def test_isolation_failure_prevents_inference(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("rendezvous.live.ROOT", Path(tmp)),
            patch("sys.argv", ["live", "draft", "--run", "--prior-usd", "0"]),
            patch(
                "rendezvous.live.check", side_effect=RuntimeError("Read allowed")
            ) as check,
            patch("rendezvous.live.client") as client,
        ):
            with self.assertRaisesRegex(RuntimeError, "Read allowed"):
                main()
            check.assert_called_once_with(Path(tmp) / "1" / "private-seeds.json")
            client.assert_not_called()

    def test_no_source_or_seed_in_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeds = json.loads(seed_file(root).read_text())
            self.assertEqual(len(set(seeds)), 4)
            requests = []

            def answer(job):
                requests.append(job["prompt"])
                return "0" if "/board/" in job["key"] else "NONE"

            run(1, "play", root, answer, 2)
            self.assertEqual(len(requests), 38)
            for prompt in requests:
                for marker in (
                    "130 minus",
                    "def sample(",
                    "rng.",
                    "game.py",
                    "710000",
                    *map(str, seeds),
                ):
                    self.assertNotIn(marker, prompt)
            np.testing.assert_array_equal(city(1, root)[2][1], city(1, root)[2][1])
            seed_file(root).unlink()
            with self.assertRaises(RuntimeError):
                city(1, root)

    def test_review(self):
        with tempfile.TemporaryDirectory() as f:
            folder = Path(f)
            self.assertIsNone(
                resource(folder, "neutral", "draft", "Just a note", None)[1]
            )
            with self.assertRaises(RuntimeError):
                resource(folder, "neutral", "draft", "```python\nx=1\n```", None)

    def test_arms(self):
        def ask(j):
            self.assertNotIn("choose(row)", j["prompt"])
            self.assertNotIn("Implement fit", j["prompt"])
            return "NONE"

        self.assertEqual(len(prepare(1, ask)), 12)


if __name__ == "__main__":
    unittest.main()
