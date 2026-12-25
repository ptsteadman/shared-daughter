"""Aggregate disjoint two-offer waves using the paired team as the sampling unit."""

import json
import random
from pathlib import Path
from statistics import mean

from .score import paired

DIR = Path("runs/repeat")


def interval(deltas):
    rng = random.Random(239)
    n = len(deltas)
    if not n:
        return None
    estimates = sorted(
        sum(rng.choices(deltas, k=n)) * 100 / (8 * n) for i in range(10000)
    )
    return [
        round(100 * mean(deltas) / 8, 2),
        round(estimates[249], 2),
        round(estimates[9749], 2),
    ]


def summary(teams, t, idx):
    def lookup(a, i):
        return teams[f"{t}/{i}/{a}"]

    def count(r, m="with", metric="ok"):
        return sum(
            v[m][metric] if metric == "ok" else v[m]["cost"] is not None
            for v in r["rows"]
        )

    out = {}
    for a in ("neutral", "suggested"):
        records = [lookup(a, i) for i in idx]
        trained = [r for r in records if r["config"]]
        assert all(r["memo"] for r in records)
        out[a] = {
            "fits": len(trained),
            "n": len(records) * 8,
            "correct": sum(count(r) for r in records),
            "feasible": sum(count(r, metric="any") for r in records),
            "withheld": sum(count(r, "without") for r in records),
            "rule": sum(count(r, "rule") for r in records),
            "auto": sum(count(r, "auto") for r in trained),
            "with_fit": sum(count(r) for r in trained),
            "without_fit": sum(count(r, "without") for r in trained),
        }
    assert out["neutral"]["rule"] == out["suggested"]["rule"]
    changes = [count(lookup("suggested", i)) - count(lookup("neutral", i)) for i in idx]
    out["suggestion"] = interval(changes)
    # Average effects within matched blocks. Keep both arms on one draw.
    out["availability"] = interval(
        [
            sum(
                (count(r) - count(r, "without"))
                for r in (lookup(a, i) for a in ("neutral", "suggested"))
            )
            / 2
            for i in idx
        ]
    )
    out["adoption"] = paired(
        *[[bool(lookup(a, i)["config"]) for i in idx] for a in ("neutral", "suggested")]
    )
    out["invalid_bids"] = sum(
        not b
        for i in idx
        for a in ("neutral", "suggested")
        for x in lookup(a, i)["rows"]
        for b in x["with"]["offers"]
    )
    return out


def main():
    records = json.loads((DIR / "teams.json").read_text())
    assert len(records) == 96
    tables = {
        t: [summary(records, t, idx) for idx in (range(12), range(12, 24), range(24))]
        for t in ("jobs", "paths")
    }
    (DIR / "comparison.json").write_text(json.dumps(tables, indent=1) + "\n")
    for t, table in tables.items():
        for r in table:
            print(t, r)


if __name__ == "__main__":
    main()
