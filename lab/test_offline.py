"""Offline unit tests and optional parity checks against the original Node scripts."""

import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import offline

LAB = Path(__file__).resolve().parent
SNAPSHOT = LAB.parent / "snapshot"
spec = importlib.util.spec_from_file_location(
    "snapshot_summary", SNAPSHOT / "summarize.py"
)
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)


def node_logs(directory, script, flags=()):
    # Capture console arguments as JSON to avoid parsing Node's object formatting.
    program = """
    console.log = (...args) => process.stdout.write(JSON.stringify(args) + "\\n");
    process.argv = ["node", "script", ...JSON.parse(process.env.TEST_FLAGS)];
    await import("./" + process.env.TEST_SCRIPT);
    """
    import os

    env = dict(os.environ, TEST_FLAGS=json.dumps(flags), TEST_SCRIPT=script)
    result = subprocess.run(
        ["node", "--input-type=module", "-e", program],
        cwd=directory,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


class OfflineTests(unittest.TestCase):
    def test_rounding_and_ties(self):
        self.assertEqual(offline.display(1.005), 1.0)
        self.assertEqual(offline.display(1.125), 1.13)
        self.assertEqual(offline.display(-1.125), -1.13)
        self.assertEqual(offline.argmax([1, 3, 3]), 1)

    def test_replay_validation(self):
        source = [{"prompt": "one"}, {"prompt": "two"}]
        row = {"id": 1, "model": "m", "prompt": "two"}
        self.assertEqual(offline.replay_status(source, [row], "m")["remaining"], [0])
        for rows in (
            [row, row],
            [dict(row, model="other")],
            [dict(row, prompt="bad")],
            [dict(row, id=-1)],
        ):
            with self.assertRaises(ValueError):
                offline.replay_status(source, rows, "m")

    def test_archived_results(self):
        self.assertEqual(
            offline.check_replay("qwen.qwen3-next-80b-a3b")["remaining"], []
        )
        actual = offline.compare(
            offline.read("student-cases.json"),
            [
                offline.read("student-decisions.json"),
                offline.read("bedrock-decisions.json"),
            ],
        )
        self.assertEqual(actual, offline.read("comparison.json"))

    @unittest.skipUnless(shutil.which("node"), "Node required for JS parity")
    def test_lab_js_parity(self):
        for flags in ((), ("--student",), ("--bedrock",)):
            prefix = "student-" if flags else ""
            cases = offline.read(prefix + "cases.json")
            decisions = offline.read(
                ("bedrock-" if flags == ("--bedrock",) else prefix) + "decisions.json"
            )
            for script, function in (
                ("grade.mjs", offline.grade),
                ("choice-audit.mjs", offline.audit),
            ):
                with self.subTest(flags=flags, script=script):
                    expected = [args[0] for args in node_logs(LAB, script, flags)]
                    self.assertEqual(function(cases, decisions["results"]), expected)
        expected = json.loads(node_logs(LAB, "compare.mjs")[0][0])
        self.assertEqual(
            offline.compare(
                offline.read("student-cases.json"),
                [
                    offline.read("student-decisions.json"),
                    offline.read("bedrock-decisions.json"),
                ],
            ),
            expected,
        )
        self.assertEqual(
            offline.subgroup(offline.read("votes.json")),
            [args[0] for args in node_logs(LAB, "subgroup.mjs")],
        )

    @unittest.skipUnless(shutil.which("node"), "Node required for JS parity")
    def test_snapshot_js_parity(self):
        logs = node_logs(SNAPSHOT, "summarize.cjs")
        for offset, mode in ((0, "plain"), (5, "mask")):
            name, subject_string = logs[offset]
            self.assertEqual(name, mode)
            actual = snapshot.summarize(mode)
            self.assertEqual(actual["subjects"], subject_string)
            for metrics, values in zip(
                actual["metrics"], logs[offset + 1 : offset + 5]
            ):
                n, correct, accuracy, label, count, shift_label, shifted = values
                self.assertEqual(label, "count")
                self.assertEqual(shift_label, "shift-label")
                self.assertEqual(
                    metrics,
                    {
                        "n": n,
                        "correct": correct,
                        "accuracy": accuracy,
                        "count": count,
                        "shiftLabel": shifted,
                    },
                )
        self.assertEqual(
            snapshot.summarize_fresh(),
            [args[0] for args in node_logs(SNAPSHOT, "summarize-fresh.cjs")],
        )


if __name__ == "__main__":
    unittest.main()
