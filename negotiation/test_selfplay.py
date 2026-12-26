import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from diplomacy import Game

from .selfplay import play, private, setup
from .selfplay_data import HERE, audit_prompts, check, rows, training
from .subscription import MODEL, Sessions


class SelfPlay(unittest.TestCase):
    def test_inbox(self):
        a = [1, "FRANCE", "GERMANY", "yes"]
        b = [1, "AUSTRIA", "GERMANY", "no"]
        self.assertEqual(private([a, b], "FRANCE"), [a])
        self.assertEqual(private([a, b], "GERMANY"), [a, b])

    def test_simultaneous(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            api = Sessions(path, model=MODEL)
            g = Game()
            state = {k: g.get_state()[k] for k in ("units", "centers", "name")}
            _, menus = setup(state)

            def action(item):
                key, text = item
                p = next(c for c in menus if key.endswith(c))
                if "orders" in key:
                    reply = {
                        "orders": {
                            loc: next(o for o in options if o.endswith(" H"))
                            for loc, options in menus[p].items()
                        }
                    }
                else:
                    reply = {"mail": {"FRANCE": "secret"} if p == "ENGLAND" else {}}
                (path / (key + ".json")).write_text(
                    json.dumps(
                        {
                            "requested_model": MODEL,
                            "session": key,
                            "prompt": api.header + text,
                        }
                    )
                )
                return reply

            api.one = Mock(side_effect=action)
            episode = play(
                api,
                {"episode": "a", "state": state, "split": "train", "screened": False},
                "a",
            )
            self.assertEqual(len(audit_prompts(api, episode)), 21)
            self.assertEqual(check(episode, list(rows(episode)))["positive"], 0)
            self.assertNotIn("secret", (path / "ar1FRANCE.json").read_text())
            self.assertIn("secret", (path / "ar2FRANCE.json").read_text())
            self.assertNotIn("secret", (path / "aordersGERMANY.json").read_text())
            episode["mail"][0][2] = "ITALY"
            with self.assertRaises(ValueError):
                audit_prompts(api, episode)

    def test_cutoffs(self):
        from .selfplay_probe import through

        original = [
            {
                "view": {"mail": [[1, "A", "B", "first"], [2, "B", "A", "second"]]},
                "supported": True,
            }
        ]
        for i in range(3):
            self.assertEqual(len(through(original, i)[0]["view"]["mail"]), i)
        self.assertEqual(
            through(original, 1, mask=True)[0]["view"]["mail"], [[1, "A", "B", "xxxxx"]]
        )
        self.assertEqual(len(original[0]["view"]["mail"]), 2)

    def test_public_rows(self):
        train = training()
        dev = [
            json.loads(line) for line in (HERE / "dev.jsonl").read_text().splitlines()
        ]
        self.assertFalse({r["episode"] for r in train} & {r["episode"] for r in dev})
        episodes = [
            json.loads(line)
            for line in (HERE / "episodes.jsonl").read_text().splitlines()
        ]
        self.assertEqual(len(episodes), 6)
        for ep in episodes:
            batch = list(rows(ep))
            self.assertEqual(
                batch, [r for r in train + dev if r["episode"] == ep["episode"]]
            )
            check(ep, batch)
            for r in batch:
                v = r["view"]
                self.assertFalse(
                    set(v) & {"orders", "supported", "own_orders", "after_movement"}
                )
                self.assertTrue(
                    all(set(m[1:3]) == {v["country"], v["other"]} for m in v["mail"])
                )
