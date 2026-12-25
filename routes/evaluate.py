"""Audit role isolation and grade paired observations. No network access."""

import itertools
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from data import sample
from deploy import materials, schedule, scout
from prep import eligible, heldout
from run import MODEL, pick, reader, route


def file(name):
    return json.loads(Path(name + ".json").read_text())


def test_paired(d):
    n = sum(v != 0 for v in d)
    if n == 0:
        return 1.0
    k = min(sum(v > 0 for v in d), sum(v < 0 for v in d))
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


keys = file("key")
ratings = file("ratings")
print("planning")
assert (
    set(file("raterA")["adopt"])
    == set(file("raterB")["adopt"])
    == set(ratings["adopt"])
)
for metric in ["propose", "adopt", "implement", "residual"]:
    teams = [keys[k].split("/")[0] for k in ratings[metric]]
    pair = [
        (int(f"{i}-neutral" in teams), int(f"{i}-suggested" in teams))
        for i in range(12)
    ]
    print(
        metric,
        "teams",
        Counter(pair),
        "decisions",
        Counter(k.split("-")[1] for k in teams),
        "sign p",
        test_paired([b - a for a, b in pair]),
    )
assets = materials()
assert set(assets[1]) == {keys[k].split("/")[0] for k in ratings["implement"]}
assert len({x["id"] for x in sample() + heldout() + eligible("test")[192:264]}) == 264
for study in ["prep", "label"]:
    cases, orders = schedule(study)
    records = [
        json.loads(s) for s in Path(study + "-eval.jsonl").read_text().splitlines()
    ]
    cache = {x["id"]: x for x in records}
    assert len(cache) == len(records) == len(cases) * len(orders[0]) * 3
    assert all(r["model"] == MODEL for r in records)
    positions = {k: i for i, k in enumerate(cache)}
    scores = defaultdict(Counter)
    all_rows = []
    for i, x in enumerate(cases):
        last = -1
        for pos, arm in enumerate(orders[i]):
            row = Counter(maps=1)
            chosen = []
            for k, g in enumerate(x["groups"]):
                key = f"{x['id']}/{arm}/{k}"
                r = cache[key]
                assert positions[key] > last
                prompt, adv = scout(study, arm, x, i, k, assets)
                assert prompt == r["prompt"]
                choice = pick({"indices": g, "response": r["text"]})
                if choice is not None:
                    chosen.append(choice)
                row["choices"] += int(choice is not None)
                if adv is not None:
                    row["suggestions"] += 1
                    row["agreed"] += int(choice == g[adv])
            key = f"{x['id']}/{arm}/read"
            r = cache[key]
            last = positions[key]
            assert r["prompt"] == reader(x, chosen)
            row["received"] = int(set(x["support"]) <= set(chosen))
            row["right"] = int(route({"response": r["text"]}) == x["answer"])
            row["grounded"] = row["received"] * row["right"]
            scores[arm].update(row)
            scores[(arm, pos)].update(row)
            all_rows.append(
                dict(index=i, case=x["id"], arm=arm, slot=pos, selected=chosen, **row)
            )
    print(study, "stops", Counter(r["stop"] for r in records))
    for k, v in scores.items():
        print(k, dict(v))
    Path(study + "-scored.json").write_text(json.dumps(all_rows, indent=1) + "\n")
    for a, b in (
        [("neutral", "suggested")]
        if study == "prep"
        else [("other", "own"), ("unlabeled", "own")]
    ):
        for metric in (
            ["received", "right"]
            if study == "prep"
            else ["received", "right", "agreed"]
        ):
            v = {
                arm: sorted(
                    [x for x in all_rows if x["arm"] == arm], key=lambda x: x["index"]
                )
                for arm in (a, b)
            }
            d = [y[metric] - x[metric] for x, y in zip(v[a], v[b])]
            print(
                metric,
                b,
                "minus",
                a,
                Counter(d),
                "by first condition",
                [
                    (
                        first,
                        sum(val for val, order in zip(d, orders) if order[0] == first),
                    )
                    for first in sorted(set(orders[0]))
                ],
            )
            if study == "prep":
                blocks = [sum(d[i : i + 8]) for i in range(0, len(d), 8)]
                print(
                    "pair totals",
                    blocks,
                    "two-sided block sign-flip probability",
                    sum(
                        abs(sum(x * y for x, y in zip(blocks, s))) >= abs(sum(blocks))
                        for s in itertools.product([-1, 1], repeat=12)
                    )
                    / 4096,
                )
            if metric == "right":
                print(
                    "identical evidence sets",
                    sum(x["selected"] == y["selected"] for x, y in zip(v[a], v[b])),
                )
