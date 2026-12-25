#!/usr/bin/env python3
"""Summarize archived plain/masked generations and fresh judgments offline."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(prefix):
    return [
        row
        for part in range(4)
        for row in json.loads(
            (ROOT / f"{prefix}{part}.json").read_text(encoding="utf-8")
        )
    ]


def summarize(mode):
    data = sorted(rows(mode), key=lambda row: row["k"])
    subjects = list(dict.fromkeys(row["subject"] for row in data))
    if (
        len(data) != 128
        or len(subjects) != 32
        or any(
            row["k"] != k
            or row["truth"] != k % 32
            or len(row["answers"]) != 17
            or any(
                len(answer) != 8
                or (mode == "mask" and any(ch in subjects for ch in answer))
                for answer in row["answers"]
            )
            for k, row in enumerate(data)
        )
    ):
        raise ValueError("Invalid archived generation dimensions")
    metrics = []
    for n in (1, 4, 8, 17):
        correct = shuffled = 0
        count_score = 0.0
        for row in data:
            correct += row["pred"][str(n)] == row["truth"]
            shuffled += row["pred"][str(n)] == (row["truth"] + 1) % 32
            text = "".join(row["answers"][:n])
            frequencies = [text.count(subject) for subject in subjects]
            best = max(frequencies)
            if frequencies[row["truth"]] == best:
                count_score += 1 / frequencies.count(best)
        metrics.append(
            {
                "n": n,
                "correct": correct,
                "accuracy": correct / len(data),
                "count": count_score / len(data),
                "shiftLabel": shuffled / len(data),
            }
        )
    return {"mode": mode, "subjects": "".join(subjects), "metrics": metrics}


def summarize_fresh():
    data = rows("fresh")
    output = []
    for subject in ("月", "花", "both"):
        selected = [r for r in data if r[1] == subject or subject == "both"]
        right = sum(r[3] > 0 for r in selected)
        wrong = sum(r[3] < 0 for r in selected)
        output.append(
            {
                "sub": subject,
                "right": right,
                "wrong": wrong,
                "ties": len(selected) - right - wrong,
                "acc": 0.5 + (right - wrong) / (2 * len(selected)),
            }
        )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("plain", "mask", "fresh", "all"), default="all", nargs="?"
    )
    mode = parser.parse_args().mode
    result = {}
    for name in ("plain", "mask"):
        if mode in (name, "all"):
            result[name] = summarize(name)
    if mode in ("fresh", "all"):
        result["fresh"] = summarize_fresh()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
