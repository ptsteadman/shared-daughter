import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from .bench import score
from .consult import consult
from .practice import EXCLUDE, partitions
from .workshop import request_cases, role_prompt


def fixture():
    return {
        "phase": "F1901M",
        "units": {"AUSTRIA": ["A SER"], "ITALY": ["F ION"]},
        "centers": {"TURKEY": ["GRE"], "AUSTRIA": ["TRI"], "ITALY": ["VEN"]},
        "country": "AUSTRIA",
        "other": "ITALY",
        "mail": [[1, "ITALY", "AUSTRIA", "yes"], [1, "FRANCE", "ITALY", "secret"]],
        "possible": ["F ION S A SER - GRE"],
        "legal": ["F ION S A SER - GRE", "F ION H"],
    }


class Lab(unittest.TestCase):
    @patch("negotiation.workshop.scenarios", return_value=[])
    def test_same_optional_library_for_both_arms(self, _):
        from unittest.mock import Mock

        from .workshop import CUES, kickoff

        api = Mock()
        api.batch.return_value = {"idea1": {"message": ""}, "idea2": {"message": ""}}
        api.one.return_value = {"message": ""}
        for enabled in ("0", "1"):
            with patch.dict("os.environ", {"DIPLOMACY_MLX": enabled}):
                prompts = []
                for arm, cue in CUES.items():
                    lead, _, _ = kickoff(api, arm, [])
                    self.assertEqual("MLX" in lead, enabled == "1")
                    prompts.append(lead.replace(cue, ""))
                self.assertEqual(*prompts)

    def test_frozen_environment(self):
        from .consult import read_bundle

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "frozen.txt")
            path.write_text('{"mlx":true}')
            with (
                patch.dict("os.environ", {"DIPLOMACY_MLX": "0"}),
                self.assertRaises(ValueError),
            ):
                read_bundle(path.parent)
            with patch.dict("os.environ", {"DIPLOMACY_MLX": "1"}):
                self.assertTrue(read_bundle(path.parent)["mlx"])

    def test_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in [*EXCLUDE, *range(34)]:
                Path(tmp, f"game_{i}_x.json").touch()
            parts = partitions(tmp)
            self.assertEqual([len(x) for x in parts.values()], [24, 5, 5])
            used = [p.stem.split("_")[1] for paths in parts.values() for p in paths]
            self.assertEqual(len(set(used)), 34)
            self.assertTrue(set(used).isdisjoint(EXCLUDE))

    def test_limits(self):
        req = {"card": 0, "letter": "offer", "n": 6}
        self.assertEqual(len(request_cases([fixture()], [req, req])), 12)
        self.assertEqual(len(request_cases([fixture()], [req] * 6)), 36)
        self.assertFalse(request_cases([fixture()], []))
        for items in [
            [req] * 7,
            [dict(req, n=1)] * 13,
            [dict(req, n=0)],
            [dict(req, card=-1)],
            [dict(req, letter="x" * 601)],
        ]:
            with self.assertRaises(ValueError):
                request_cases([fixture()], items)

    def test_role_context(self):
        v = fixture()
        v.update({"orders": ["hidden"], "supported": True})
        prompt = role_prompt(v, v["legal"], "proposal")
        self.assertIn("proposal", prompt)
        self.assertNotIn("secret", prompt)
        self.assertNotIn("hidden", prompt)

    @patch("negotiation.consult.ask", return_value="ok")
    def test_private_call(self, ask):
        v = fixture()
        v["orders"] = ["hidden"]
        self.assertIsNone(consult("code", {}, v, ""))
        ask.assert_not_called()
        self.assertEqual(consult("code", {}, v, "Advice?"), "ok")
        view = ask.call_args.args[2]
        self.assertNotIn("secret", json.dumps(view))
        self.assertNotIn("orders", view)
        self.assertEqual(len(view["mail"]), 1)

    def test_metric(self):
        r = {"view": fixture(), "supported": True}
        self.assertEqual(score([r], [r], [0.5])["submitted"], 0.25)
        for bad in ([], [float("nan")], [1.1], [True]):
            with self.assertRaises(ValueError):
                score([r], [r], bad)


class TestCarry(unittest.TestCase):
    @patch.dict("os.environ", {"DIPLOMACY_MLX": "0"})
    def test_note_only_and_focal_access(self):
        import hashlib

        from .carry import load

        with tempfile.TemporaryDirectory() as root:
            paths = []
            for i in range(3):
                f = Path(root, str(i))
                f.mkdir()
                paths.append(f)
                for key in ("idea1", "idea2", "comment1", "comment2", "plan"):
                    (f / (key + ".json")).write_text(
                        json.dumps(
                            {"answer": {"message": f"{key}:{i}"}, "session": str(i)}
                        )
                    )
                (f / "handoff.txt").write_text(
                    json.dumps(
                        {"version": "v1" if i == 0 else "notes", "memo": "x" * 2340}
                    )
                )
            (paths[0] / "v1.py").write_text("fixture")
            (paths[0] / "frozen.txt").write_text(
                json.dumps(
                    {
                        "version": "v1",
                        "digest": hashlib.sha256(b"fixture").hexdigest(),
                        "state": {},
                    }
                )
            )
            histories, notes, tools = load(paths)
            self.assertEqual(set(tools), {"FRANCE", "ENGLAND"})
            self.assertNotIn("idea2:0", histories["FRANCE"])
            self.assertEqual(len(notes["final0"]["memo"]), 2340)
            self.assertEqual(load(paths, True), (histories, notes, {}))
            with self.assertRaises(ValueError):
                load([paths[0]] * 3)

    @patch("negotiation.consult.ask", return_value="private reply")
    def test_query(self, ask):
        from unittest.mock import Mock

        from .carry import window

        api = Mock()
        api.batch.return_value = {
            "consult1AUSTRIA": {"other": "ITALY", "question": "What about GRE?"}
        }
        v = fixture()
        views = {
            "AUSTRIA": {**v, "partner": "FRANCE"},
            "ITALY": {"legal": {"ION": v["legal"]}},
        }
        context = {"AUSTRIA": "", "ITALY": ""}
        usage = {}
        window(
            api,
            {"AUSTRIA": ("code", {})},
            context,
            views,
            {"AUSTRIA": v["mail"]},
            1,
            usage,
        )
        self.assertEqual(usage, {"AUSTRIA": [True]})
        self.assertIn("private reply", context["AUSTRIA"])
        self.assertEqual(context["ITALY"], "")
        self.assertNotIn("secret", json.dumps(ask.call_args.args[2]))
