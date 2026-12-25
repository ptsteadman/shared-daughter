"""Source-matched comparison among the 84 teams that chose training."""

import collections
import functools
import json
import logging
import operator
import random
import sys

from coordination.experiment import FORMAT, parse
from coordination.tasks import game, prompt

from .calls import REPEAT, ROOT, Log, request


def main(live):
    assert REPEAT
    teams = json.loads((ROOT / "teams.json").read_text())
    log = Log("source", live)
    jobs = [[], []]
    records = []
    for name, team in teams.items():
        if not team["config"]:
            continue
        task, idx, arm = name.split("/")
        i = int(idx)
        for j, r in enumerate(team["rows"]):
            g = game(task, 201000 + 8 * i + j)
            order = (j + i + int(arm == "neutral")) % 2
            records.append((name, j, g, r, order))
            for v, src in enumerate(("auto", "rule")):
                for k in (0, 1):
                    p = prompt(g, k, r[src]["offers"][k]).replace(
                        "A shared predictor trained from practice recommends",
                        "Your team's tool recommends",
                    )
                    jobs[(v + order) % 2].append(
                        request(
                            f"{name}/{j}/{src}/{k}",
                            "Team memo: " + team["memo"] + "\n" + p,
                            256,
                            system=FORMAT,
                        )
                    )
    rng = random.Random(8003)
    for batch in jobs:
        rng.shuffle(batch)
        assert len(batch) == 1344
        log.stage(batch)
    results = {}
    for name, j, g, r, order in records:
        row = {"first": ["auto", "rule"][order]}
        for src in ["auto", "rule"]:
            offers = [
                parse(log.text(f"{name}/{j}/{src}/{k}"), len(g.options[k]))
                for k in (0, 1)
            ]
            assert all(offers)
            row[src] = {
                "offers": offers,
                "ok": g.best(offers)[0] == g.optimum(),
                "copy": sum(set(t) == set(o) for t, o in zip(r[src]["offers"], offers)),
            }
        results.setdefault(name, []).append(row)
    summary = {}
    for task in ["jobs", "paths"]:
        blocks = collections.defaultdict(list)
        for key, rs in results.items():
            if key.startswith(task + "/"):
                blocks[key.split("/")[1]].extend(rs)
        rows = functools.reduce(operator.iadd, blocks.values(), [])

        def diff(group):
            return sum(r["rule"]["ok"] - r["auto"]["ok"] for r in group)

        def sample(blocks=blocks):
            batch = rng.choices(list(blocks.values()), k=len(blocks))
            return 100 * sum(map(diff, batch)) / sum(map(len, batch))

        dist = sorted(sample() for i in range(10000))
        d = {
            "n": len(rows),
            "blocks": len(blocks),
            "ci": [dist[249], dist[9749]],
            "net": diff(rows),
        }
        for src in ["auto", "rule"]:
            d[src] = {
                "correct": sum(r[src]["ok"] for r in rows),
                "copied": sum(r[src]["copy"] for r in rows),
                "order_effect": diff([r for r in rows if r["first"] == src]),
            }
        summary[task] = d
    (ROOT / "sources.json").write_text(
        json.dumps({"summary": summary, "results": results}, indent=1) + "\n"
    )
    print(summary)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main("--run" in sys.argv)
