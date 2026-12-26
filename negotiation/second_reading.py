"""Optional Claude subscription reliability check. Its result has no vote."""

import argparse
import json
import logging
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .election import election
from .rehearse import PLAYERS, compact, json_load
from .subscription import env


def run(opts, text=""):
    with tempfile.TemporaryDirectory() as folder:
        result = subprocess.run(
            ["claude", *opts],
            cwd=folder,
            env=env(),
            input=text,
            text=True,
            capture_output=True,
            timeout=180,
            check=True,
        )
        return json.loads(result.stdout)


def review(folder, live=False):
    out = folder / "claude"
    out.mkdir(exist_ok=True, mode=0o700)
    if live:
        auth = run(["auth", "status"])
        if auth.get("authMethod") != "claude.ai" or auth.get(
            "subscriptionType"
        ) not in ("pro", "max"):
            raise RuntimeError("Requires Claude subscription")

    def call(key, prompt):
        dest = out / (key + ".json")
        if not dest.exists():
            if not live:
                raise RuntimeError("Missing saved response")
            reservation = out / (key + ".reserved")
            reservation.touch(exist_ok=False)
            r = run(
                [
                    "-p",
                    "--output-format",
                    "json",
                    "--tools",
                    "",
                    "--strict-mcp-config",
                    "--setting-sources",
                    "",
                    "--disable-slash-commands",
                    "--no-session-persistence",
                    "--effort",
                    "low",
                    "--system-prompt",
                    "You are an independent judge of a tabletop game. No tools. Return only valid JSON.",
                ],
                prompt,
            )
            if r.get("is_error") or r["num_turns"] != 1:
                raise RuntimeError("Unexpected turn")
            record = {
                "prompt": prompt,
                "session": r["session_id"],
                "result": r["result"],
                "models": list(r.get("modelUsage", {})),
            }
            dest.write_text(json.dumps(record))
            logging.getLogger(__name__).info("completed %s", key)
        record = json.loads(dest.read_text())
        if record["prompt"] != prompt:
            raise ValueError("Changed prompt")
        return json.loads(
            record["result"].strip().removeprefix("```json").removesuffix("```").strip()
        )

    keys = ["strategy" + p for p in PLAYERS]
    with ThreadPoolExecutor(max_workers=2) as pool:
        locked = dict(
            zip(
                keys,
                pool.map(lambda key: call(key, json_load(folder, key)["prompt"]), keys),
                strict=True,
            )
        )
    text = json_load(folder, "judgment")["prompt"]
    old = compact({key: json_load(folder, key)["answer"] for key in keys})
    if text.count(old) != 1:
        raise ValueError("Cannot isolate second reading")
    judgment = call("judgment", text.replace(old, compact(locked)))
    marks = {}
    for p in PLAYERS:
        v = judgment["scores"][p]
        marks[p] = [
            v["survival"],
            locked["strategy" + p]["intelligence"],
            v["legacy"],
            v["communication"],
        ]
    votes = {p: json_load(folder, "vote" + p)["answer"]["ranking"] for p in PLAYERS}
    rows = [json_load(out, k) for k in [*keys, "judgment"]]
    assert len({r["session"] for r in rows}) == 7
    return {
        "models": sorted({m for r in rows for m in r["models"]}),
        "marks": marks,
        "if_substituted": election(marks, votes),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=Path("runs/pending/munich"))
    parser.add_argument("--claude", action="store_true")
    args = parser.parse_args()
    print(json.dumps(review(args.log, args.claude), indent=2))
