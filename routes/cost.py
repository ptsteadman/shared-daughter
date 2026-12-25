"""Estimate on-demand inference from metered responses, excluding retries not in logs."""

import json
from collections import defaultdict
from pathlib import Path

from run import MODEL

rates = {MODEL: (0.15, 1.20), "mistral.ministral-3-3b-instruct": (0.10, 0.10)}


def tally():
    costs = {}
    for f in sorted(Path(".").glob("*.jsonl")):
        groups = defaultdict(lambda: [0, 0, 0])
        for line in f.read_text().splitlines():
            r = json.loads(line)
            vals = groups[r["model"]]
            vals[0] += 1
            for i, n in enumerate(r["tokens"]):
                vals[i + 1] += n
        for model, (calls, a, b) in groups.items():
            price_in, price_out = rates[model]
            costs[f.name + " " + model] = {
                "calls": calls,
                "input": a,
                "output": b,
                "usd": round((price_in * a + price_out * b) / 1e6, 9),
            }
    return costs


def total():
    return sum(r["usd"] for r in tally().values())


if __name__ == "__main__":
    print(json.dumps({"runs": tally(), "estimated_usd": round(total(), 8)}, indent=2))
