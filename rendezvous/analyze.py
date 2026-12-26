"""Keep the unit of replication at the city and independent preparation pair."""

import argparse
import json

import numpy as np

from .game import HERE
from .prepare import OUT

PILOT = (0, 25, 26)
ARMS = ("neutral", "suggested")


def metrics(scores):
    def value(key):
        return scores[str(key)]["mean"]

    def match(bits):
        return (
            value(bits) + value("BB" + bits) - value("AB" + bits) - value("BA" + bits)
        ) / 2

    return {
        "silent": value(0),
        "byte": value(8),
        "wide": value(32),
        "gain": value(8) - value(0),
        "matched": match("8"),
        "extra": match("8") - match("0"),
        "agreement": scores["8"]["agreement"],
    }


def report(root, blocks):
    rows = []
    calls = 0
    cost = 0
    for block in blocks:
        folder = root / str(block)
        log = list(map(json.loads, (folder / "ledger.jsonl").read_text().splitlines()))
        assert len(log) == 28
        for reserve, paid in zip(log[::2], log[1::2], strict=True):
            assert reserve["job"] == paid["job"] and paid["usd"] <= reserve["reserved"]
            calls += 1
            cost += paid["usd"]
        scores = json.loads((folder / "scores.json").read_text())
        m = {a: metrics(scores[a]) for a in ARMS}
        fixed = scores["fixed"]["8"]["mean"]
        effect = [
            scores["table"][bits]["mean"] - scores["fixed"][bits]["mean"]
            for bits in ("0", "8")
        ]
        row = {
            "block": block,
            **m,
            "fixed": fixed,
            "table": scores["table"]["8"]["mean"],
            "fit8": effect[1],
            "fit_extra": effect[1] - effect[0],
            "ceiling": scores["fixed"]["8"]["ceiling"],
            "prompt": m["suggested"]["byte"] - m["neutral"]["byte"],
            "vs_fixed": np.mean([m[a]["byte"] for a in ARMS]) - fixed,
            "matched": np.mean([m[a]["matched"] for a in ARMS]),
            "extra": np.mean([m[a]["extra"] for a in ARMS]),
        }
        rows.append(row)
    summary = {}
    for k in ("prompt", "vs_fixed", "matched", "extra", "fit8", "fit_extra"):
        a = np.array([r[k] for r in rows])
        summary[k] = {"mean": float(a.mean()), "positive": int((a > 0).sum())}
        if len(rows) == 24:
            means = (
                np.random.default_rng(397).choice(a, size=(20000, len(a))).mean(axis=1)
            )
            summary[k]["interval"] = np.quantile(means, [0.025, 0.975]).tolist()
    return {"calls": calls, "usd": round(cost, 9), "rows": rows, "summary": summary}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--confirm", action="store_true")
    a = p.parse_args()
    root = OUT if a.confirm else HERE / "pilot"
    r = report(root, range(1, 25) if a.confirm else PILOT)
    print(r["calls"], r["usd"], r["summary"])
    (root / "results.json").write_text(json.dumps(r, indent=2) + "\n")
