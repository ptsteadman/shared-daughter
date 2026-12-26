"""Offline design and usage scenarios. There is no inference client in this module."""

import itertools
import json
import random
from collections import Counter

from experiments.preparation import BUILD_INSTRUCTIONS as CONDITIONS
from experiments.preparation import rotate
from replication.calls import MODEL, price

from .check import OUT, ROOT, TASK

DATA = ROOT / "cooper/dataset"
PAIRS = [(1, 7), (1, 6), (2, 6)]
PRIOR = 29.18370023 + sum(
    json.loads((OUT.parent.parent / path).read_text())["usd"]
    for path in (
        "rescue/city/summary.json",
        "rendezvous/pilot/results.json",
        "rendezvous/live-pilot/summary.json",
    )
)
RULES = """Each owner receives only their own feature brief. Share information deliberately. Assign work to teammates as needed. Ship a single integration that satisfies both features. The evaluation suites are unavailable during development. Record commitments and later changes. Charge all preparation, coding, review, tool feedback and integration to the same team token budget."""


def cost(inputs, outputs):
    return round(price(MODEL, inputs, outputs), 6)


def plan():
    pools = {
        str(t.relative_to(DATA)): len(list(t.glob("feature*/feature.md")))
        for t in DATA.glob("*/task*")
    }
    assert len(pools) == 30 and max(pools.values()) == 12
    for a, b in PAIRS:
        assert all((TASK / f"feature{i}/feature.md").exists() for i in (a, b))
    rng = random.Random(38492)
    blocks = []
    base = list(itertools.product([3, 10], CONDITIONS))
    for i, (pair, rep) in enumerate(itertools.product(PAIRS, range(3))):
        if i % 4 == 0:
            rng.shuffle(base)
        order = rotate(base, i)
        assert len(set(order)) == 4
        owners = list(pair)
        if i % 2:
            owners.reverse()
        blocks.append(
            {
                "features": owners,
                "repeat": rep + 1,
                "order": [{"seats": n, "condition": a} for n, a in order],
            }
        )
    team = cost(180000, 36000)
    assert len(blocks) == 9
    return {
        "pool_sizes": dict(sorted(Counter(pools.values()).items())),
        "max_pool": max(pools, key=pools.get),
        "ten_or_more": sum(n >= 10 for n in pools.values()),
        "instructions": CONDITIONS,
        "common": RULES,
        "estimate": {
            "prior_usd": round(PRIOR, 2),
            "team_usd": team,
            "block_usd": 4 * team,
            "pilot_usd": round(36 * team, 2),
            "projected_usd": round(PRIOR + 36 * team, 2),
            "expanded_usd": round(120 * team, 2),
        },
        "status": "Design only. No model requests.",
        "blocks": blocks,
    }


if __name__ == "__main__":
    result = plan()
    (OUT / "plan.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["pool_sizes"], result["estimate"])
