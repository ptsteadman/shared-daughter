import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from .helper import reviewed
from .rehearse import PLAYERS, exchange, valid
from .subscription import Sessions, env, parse


class Mail:
    def __init__(self):
        self.round = 0
        self.prompts = []

    def batch(self, prompts):
        self.round += 1
        self.prompts.append(prompts)
        return {
            f"mail{self.round}" + p: {
                "mail": {PLAYERS[(i + 1) % len(PLAYERS)]: f"private-{p}-{self.round}"}
            }
            for i, p in enumerate(PLAYERS)
        }


class TestRehearsal(unittest.TestCase):
    def test_private_rounds(self):
        api = Mail()
        mail, shared = exchange(api, {p: p for p in PLAYERS})
        self.assertEqual(len(shared), 12)
        for p in PLAYERS:
            self.assertEqual(len(mail[p]), 4)
            for r, s, t, letter in shared:
                self.assertEqual(
                    letter in api.prompts[1]["mail2" + p], r == 1 and p in (s, t)
                )
                self.assertEqual([r, s, t, letter] in mail[p], p in (s, t))

    def test_order(self):
        menu = {"VIE": ["A VIE H"]}
        self.assertTrue(valid({"VIE": "A VIE H"}, menu))
        for choice in ({}, {"VIE": "A VIE D"}, {"VIE": "A VIE H", "PAR": "A PAR H"}):
            self.assertFalse(valid(choice, menu))

    def test_environment(self):
        with patch.dict(
            "os.environ",
            {
                "OPENAI_API_KEY": "test",
                "ANTHROPIC_API_KEY": "test",
                "AWS_PROFILE": "test",
            },
        ):
            self.assertEqual(set(env()), {"PATH", "HOME", "USER"})

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            offline = Sessions(d)
            with self.assertRaises(RuntimeError):
                offline.one(("example", "text"))
            with self.assertRaises(RuntimeError):
                reviewed(Path(d), "sample", {"python": "unstaged"})
            Path(d, "sample.py").write_text("approved")
            with self.assertRaises(RuntimeError):
                reviewed(Path(d), "sample", {"python": "changed"})
            self.assertEqual(
                reviewed(Path(d), "sample", {"python": "approved"}), "approved"
            )

    def test_tool_event_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unexpected tool"):
            parse(
                json.dumps(
                    {"type": "item.completed", "item": {"type": "command_execution"}}
                )
            )
