import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from .history import advance, matches
from .ratify import ballot
from .subscription import MODEL, Sessions
from .workshop import develop


class Selection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for key in ("plan", "idea1", "idea2", "comment1", "comment2"):
            (self.folder / (key + ".json")).write_text(
                json.dumps({"answer": {"message": key}})
            )
        (self.folder / "game_447784_fake.json").touch()
        self.api = Mock(folder=self.folder, model=MODEL)
        self.item = {"memo": "a plan", "intent": "notes", "python": ""}

    def votes(self, lead, one, two):
        return [
            {"yes": v, "would_consult": False, "comment": "feedback"}
            for v in (lead, one, two)
        ]

    def test_independent_votes(self):
        for policy, expected in (("majority", True), ("lead", False)):
            self.api.batch.side_effect = lambda p: dict(
                zip(p, self.votes(False, True, True), strict=True)
            )
            ok, n, _ = ballot(self.api, "v1", self.item, {}, policy)
            self.assertEqual((ok, n), (expected, 2))
            prompts = self.api.batch.call_args.args[0]
            self.assertNotIn("idea2", prompts["v1vote1"])
            self.assertNotIn("comment1", prompts["v1vote2"])
        self.api.batch.side_effect = lambda p: dict(
            zip(p, self.votes("yes", True, True), strict=True)
        )
        with self.assertRaises(ValueError):
            ballot(self.api, "v1", self.item, {}, "majority")

    @patch("nextstudy.source_check.check")
    def test_revise_or_exhaust(self, _):
        args = SimpleNamespace(
            selection="majority",
            games=self.folder,
            stage="finish",
            press_games=0,
            self_play=False,
        )
        for passes in (False, True):
            self.api.one.side_effect = lambda pair: dict(self.item, memo=pair[0])

            def vote(prompts, passes=passes):
                yes = passes and "v2vote1" in prompts
                return dict(zip(prompts, self.votes(False, True, yes), strict=True))

            self.api.batch.side_effect = vote
            develop(args, self.api, "lead", [], {}, {}, [])
            result = json.loads((self.folder / "handoff.txt").read_text())
            self.assertEqual(result["memo"], "v2" if passes else "")
            self.assertEqual(result["adopted"], passes)
            self.assertEqual(len(result["rounds"]), 2 if passes else 4)
            self.assertFalse((self.folder / "frozen.txt").exists())

    def test_coast(self):
        from .transfer import coast_contest

        self.assertEqual(coast_contest("NC"), "F POR")
        self.assertEqual(coast_contest("SC"), "F SPA/SC")

    def test_pin(self):
        session = Sessions(self.folder, model=MODEL)
        self.assertIn(MODEL, session.header)
        self.assertIn("same model", session.header)
        self.assertNotIn(MODEL, Sessions(self.folder).header)

    def test_support_and_retreat(self):
        self.assertTrue(
            matches(
                "A BUR S A MUN - RUH", {"type": "SUPPORT", "from": "Mun", "to": "Ruh"}
            )
        )
        self.assertFalse(
            matches("A BUR S A MUN", {"type": "SUPPORT", "from": "Mun", "to": "Ruh"})
        )
        units = {"POR": ("FRANCE", "F POR")}
        retreat = {"type": "MOVE", "result": "SUCCEEDS", "to": "Spa", "to_coast": "nc"}
        self.assertEqual(
            advance(units, {"POR": {"type": "HOLD", "retreat": retreat}}),
            {"SPA": ("FRANCE", "F SPA/NC")},
        )
