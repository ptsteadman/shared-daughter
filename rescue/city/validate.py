"""Compact event evidence for the three-role fixture. Offline by default."""

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from .analyze import ROOT

SEEDS = (3, 4, 5)
ARMS = ("blind", "relay")


def extract_run(folder):
    world = defaultdict(dict)
    scores = {}
    commands = defaultdict(int)
    observed = set()
    for row in (folder / "logs/kernel-out.log").read_text().splitlines():
        if row.startswith("CITY "):
            _, t, score, size, _count, *_ = row.split()
            scores[int(t)] = float(score)
            commands["radio_bytes"] += int(size)
            for key, value in re.findall(r"(AK\w+)=(\d+)", row):
                commands[key] += int(value)
        if row.startswith("CIV "):
            t, c, h, d, b, p, *_ = map(int, row.split()[1:])
            world[t][c] = (h, d, b, p)
        if row.startswith("SEEN "):
            line = row.split()
            if line[7] != "-" and line[6] != "-" and int(line[6]) > 0:
                observed.add((int(line[1]), int(line[2]), int(line[7])))
    assert sorted(scores) == list(range(1, 151))
    assert all(len(world[t]) == 100 for t in scores)
    for t, s in scores.items():
        alive = sum(h > 0 for h, _, _, _ in world[t].values())
        hp = sum(h for h, _, _, _ in world[t].values())
        assert math.isclose(s, alive * math.exp(-5 * (1 - hp / 1e6)))
    trace = []
    for row in (folder / "agents").read_text().splitlines():
        if row.startswith(("REPORT ", "DIVERT ")):
            kind, t, unit, site = row.split()
            trace.append([kind, int(t), int(unit), int(site)])
    events = []
    for c, (h, d, b, p) in sorted(world[5].items()):
        if b <= 0 or h <= 0:
            continue
        hp, _, buried, _end = world[150][c]
        freed = next((t for t in range(6, 151) if not world[t][c][2]), None)
        refuge = next(
            (t for t in range(6, 151) if world[t][c][3] in (38218, 44678)), None
        )
        events.append(
            {
                "person": c,
                "site": p,
                "hp5": h,
                "damage5": d,
                "buried5": b,
                "hp150": hp,
                "buried150": buried,
                "freed": freed,
                "refuge": refuge,
            }
        )
    return {
        "events": events,
        "trace": sorted(trace),
        "commands": dict(commands),
        "scores": [scores[t] for t in (5, 50, 100, 150)],
        "alive": alive,
        "hp": hp_total(world[150]),
        "reports_seen": sum(
            any((s, u, p) in observed for s in range(1, t + 1))
            for k, t, u, p in trace
            if k == "REPORT"
        ),
    }


def hp_total(people):
    return sum(v[0] for v in people.values())


def summarize(run):
    events = run["events"]
    trace = run["trace"]
    reports = [(t, p) for k, t, u, p in trace if k == "REPORT"]
    redirects = {(u, p) for k, t, u, p in trace if k == "DIVERT"}
    assert math.isclose(
        run["scores"][-1], run["alive"] * math.exp(-5 * (1 - run["hp"] / 1e6))
    )
    return {
        "score": round(run["scores"][-1], 6),
        "alive": run["alive"],
        "trapped": len(events),
        "freed": sum(bool(e["freed"]) for e in events),
        "delivered": sum(bool(e["refuge"]) and e["hp150"] > 0 for e in events),
        "reports": len(reports),
        "bytes": run["commands"]["radio_bytes"],
        "diversions": len(redirects),
        "sites": len({p for _, p in redirects}),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    path = ROOT / "handoffs.json"
    if args.extract:
        trials = {
            str(seed): {
                arm: extract_run(args.extract / f"roles{arm}{seed}") for arm in ARMS
            }
            for seed in SEEDS
        }
        path.write_text(json.dumps(trials, separators=(",", ":")) + "\n")
    trials = json.loads(path.read_text())
    results = {}
    for seed, pair in trials.items():
        control, test = (pair[k] for k in ARMS)

        def initial(run):
            return [
                tuple(e[k] for k in ("person", "site", "hp5", "damage5", "buried5"))
                for e in run["events"]
            ]

        assert initial(control) == initial(test)
        assert control["scores"][0] == test["scores"][0]
        results[seed] = {arm: summarize(pair[arm]) for arm in ARMS}
        assert not results[seed]["blind"]["diversions"]
        print(seed, results[seed])
    (ROOT / "handoff_results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
