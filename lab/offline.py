#!/usr/bin/env python3
"""Replay and audit archived decisions. No inference or network access."""

import argparse
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LETTERS = "ABCD"


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def display(value):
    """Match JavaScript Number(value.toFixed(2)) for finite numbers."""
    return float(
        Decimal.from_float(float(value)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )


def argmax(values):
    return max(range(len(values)), key=values.__getitem__)


def compare(cases, readers):
    output = []
    for reader in readers:
        results = reader["results"]
        if len(results) != len(cases) * 6:
            raise ValueError("Unexpected number of results")
        hist = [0] * 4
        matched = input_tokens = output_tokens = 0
        for row, local in zip(results, readers[0]["results"]):
            if any(row[k] != local[k] for k in ("prompt", "t", "i", "condition")):
                raise ValueError("Reader prompts do not align")
            letter = row["reply"].strip()
            if len(letter) != 1 or letter not in LETTERS:
                raise ValueError("Expected a single A-D reply")
            v = LETTERS.index(letter)
            hist[v] += 1
            shown = [
                display(x)
                for x in cases[row["t"]]["reports"][row["i"]][row["condition"]]
            ]
            matched += shown[v] == max(shown)
            usage = row.get("usage") or {}
            input_tokens += usage.get("inputTokens", 0)
            output_tokens += usage.get("outputTokens", 0)
        paired = dict.fromkeys(("both", "errorOnly", "rawOnly", "neither"), 0)
        for case in cases:
            outcomes = []
            for condition in ("error", "raw"):
                votes = [
                    r
                    for r in results
                    if r["t"] == case["t"] and r["condition"] == condition
                ]
                if len(votes) != 3:
                    raise ValueError("Expected three votes per condition")
                counts = [sum(r["reply"].strip() == c for r in votes) for c in LETTERS]
                outcomes.append(argmax(counts) == case["target"])
            error, raw = outcomes
            key = (
                ("both" if raw else "errorOnly")
                if error
                else ("rawOnly" if raw else "neither")
            )
            paired[key] += 1
        output.append(
            {
                "model": reader["model"],
                "matched": matched,
                "hist": hist,
                "paired": paired,
                "tokens": {"inputTokens": input_tokens, "outputTokens": output_tokens}
                if input_tokens
                else None,
            }
        )
    return output


def grade(cases, results):
    if len(results) != len(cases) * 6:
        raise ValueError("Unexpected number of results")
    output = []
    for condition in ("error", "raw"):
        valid = correct = agreed = oracle = 0
        for case in cases:
            votes = [0] * 4
            turns = [
                r
                for r in results
                if r["condition"] == condition and r["t"] == case["t"]
            ]
            if len({r["i"] for r in turns}) != 3:
                raise ValueError("Expected three distinct readers")
            for turn in turns:
                match = re.match(
                    r"^([ABCD])\b", turn["reply"].strip(), re.IGNORECASE | re.ASCII
                )
                if not match:
                    continue
                v = LETTERS.index(match[1].upper())
                valid += 1
                votes[v] += 1
                agreed += (
                    v
                    == case["reports"][turn["i"]][
                        "residual" if condition == "error" else "direct"
                    ]
                )
            correct += max(votes) > 0 and argmax(votes) == case["target"]
            oracle += (
                case["predictions"]["residual" if condition == "error" else "majority"]
                == case["target"]
            )
        output.append(
            {
                "condition": condition,
                "valid": valid,
                "agreed": agreed,
                "turns": len(cases) * 3,
                "correct": correct,
                "oracle": oracle,
                "trials": len(cases),
            }
        )
    return output


def audit(cases, results):
    output = []
    for method in ("error", "raw"):
        histogram = dict.fromkeys(LETTERS, 0)
        ties = any_maximum = mismatch = 0
        for row in results:
            if row["condition"] != method:
                continue
            numbers = cases[row["t"]]["reports"][row["i"]][method]
            shown = [display(v) for v in numbers]
            prompt_values = [
                float(line.split(" ")[-1])
                for line in row["prompt"].strip().split("\n")[-4:]
            ]
            if prompt_values != shown:
                raise ValueError("Prompt values differ from archived reports")
            high = max(shown)
            ties += shown.count(high) > 1
            mismatch += argmax(shown) != argmax(numbers)
            letter = row["reply"].strip()
            if len(letter) != 1 or letter not in LETTERS:
                continue
            histogram[letter] += 1
            any_maximum += shown[LETTERS.index(letter)] == high
        output.append(
            {
                "method": method,
                "histogram": histogram,
                "ties": ties,
                "anyMaximum": any_maximum,
                "changedArgmaxAfterRounding": mismatch,
            }
        )
    return output


def subgroup(data):
    output = []
    for method, index in (("raw", 2), ("residual", 3)):
        buckets = [{"n": 0, "wins": 0} for _ in range(2)]
        ties = neutral = 0
        for row in data:
            target, common = row[:2]
            counts = [0] * 4
            for vote in row[index]:
                counts[vote] += 1
            high = max(counts)
            tied = counts.count(high)
            bucket = buckets[int(target == common)]
            bucket["n"] += 1
            bucket["wins"] += argmax(counts) == target
            ties += tied > 1
            neutral += (counts[target] == high) / tied
        output.append(
            {
                "method": method,
                "different": buckets[0],
                "same": buckets[1],
                "ties": ties,
                "tieNeutralAccuracy": neutral / len(data),
            }
        )
    return output


def replay_status(source, saved, model):
    """Validate the saved replay log and list IDs still missing, without calling a model."""
    done = set()
    for row in saved:
        index = row["id"]
        if (
            not isinstance(index, int)
            or not 0 <= index < len(source)
            or index in done
            or row["model"] != model
            or row["prompt"] != source[index]["prompt"]
        ):
            raise ValueError("Invalid or duplicate replay entry")
        done.add(index)
    return {
        "model": model,
        "remaining": [i for i in range(len(source)) if i not in done],
        "outputLimit": 5,
    }


def check_replay(model):
    source = read("student-decisions.json")["results"]
    log = ROOT / "bedrock-replay.jsonl"
    saved = (
        [
            json.loads(line)
            for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if log.exists()
        else read("bedrock-decisions.json")["results"]
    )
    if len(source) != 192:
        raise ValueError("Expected 192 archived prompts")
    status = replay_status(source, saved, model)
    if not status["remaining"]:
        archived = read("bedrock-decisions.json")
        if archived["model"] != model or archived["results"] != sorted(
            saved, key=lambda row: row["id"]
        ):
            raise ValueError("Completed replay differs from archived decisions")
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("compare", "grade", "audit", "subgroup", "replay-check")
    )
    parser.add_argument(
        "--model", default="qwen.qwen3-next-80b-a3b", help="Expected replay model ID"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--student", action="store_true")
    group.add_argument("--bedrock", action="store_true")
    args = parser.parse_args()
    if args.command == "replay-check":
        result = check_replay(args.model)
    elif args.command == "compare":
        result = compare(
            read("student-cases.json"),
            [read("student-decisions.json"), read("bedrock-decisions.json")],
        )
    elif args.command == "subgroup":
        result = subgroup(read("votes.json"))
    else:
        prefix = "student-" if args.student or args.bedrock else ""
        decisions = (
            "bedrock-decisions.json" if args.bedrock else prefix + "decisions.json"
        )
        func = grade if args.command == "grade" else audit
        result = func(read(prefix + "cases.json"), read(decisions)["results"])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
