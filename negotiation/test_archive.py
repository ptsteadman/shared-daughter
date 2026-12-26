import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from diplomacy import Game

from .archive import compact, index, opening
from .press_data import opportunities, paired, sample


def fixture():
    g = Game()
    g.clear_units()
    g.set_units("AUSTRIA", ["A SER"])
    g.set_units("ITALY", ["F ION"])
    phases = []
    for name in ("S1901M", "F1901M", "S1902M", "F1902M"):
        mail = [
            {
                "sender": "ITALY",
                "recipient": r,
                "phase": name,
                "time_sent": i,
                "message": r,
            }
            for i, r in enumerate(["AUSTRIA", "GLOBAL", "GERMANY"])
        ]
        phases.append(
            {
                "name": name,
                "state": g.get_state(),
                "orders": {
                    "AUSTRIA": ["A SER - GRE"],
                    "ITALY": ["F ION S A SER - GRE"],
                },
                "messages": mail,
            }
        )
    return {"id": "example", "map": "standard", "phases": phases}


class Archive(unittest.TestCase):
    def test_mail_and_legality(self):
        phases = compact(fixture())
        self.assertEqual(len(phases[0]["mail"]), 2)
        rows = list(opportunities(Game(), phases, "test"))
        self.assertEqual(sum(r["supported"] for r in rows), 4)
        self.assertTrue(all(m[3] == "AUSTRIA" for r in rows for m in r["view"]["mail"]))
        phases[0]["orders"]["AUSTRIA"] = ["A SER - PAR"]
        self.assertFalse(list(opportunities(Game(), phases[:1], "test")))

    def test_old_and_changed_ids(self):
        game = fixture()
        key = opening([p["units"] for p in compact(game)])
        lines = [json.dumps(game), json.dumps({**game, "id": "changed"})]
        for blocked, retained in ((set(), 1), ({key}, 0)):
            db = sqlite3.connect(":memory:")
            try:
                stats = index(lines, db, blocked)
                self.assertEqual(stats["retained"], retained)
            finally:
                db.close()

    def test_splits_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "archive.db")
            db = sqlite3.connect(path)
            with db:
                index([json.dumps(fixture())], db, set())
                db.execute("UPDATE games SET opening='0'")
            db.close()
            self.assertEqual(len(sample(path, 1, held=True)), 1)
            with self.assertRaises(ValueError):
                sample(path, 1)
            with self.assertRaises(ValueError):
                sample(path, 1, held=True, source="ai_bench")

    def test_game_weight(self):
        self.assertEqual(paired([0, 1], [1, 0])["lower_error"], 1)
