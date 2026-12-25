"""Reconstruct all comparisons from archived K3 text and frozen policies."""

import itertools
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from data import check, ends, parse
from prep import eligible
from run import heuristic, reader, route

from coordination.experiment import parse as bid
from coordination.learner import rank
from coordination.tasks import game
from lab.offline import grade

from .calls import REPEAT, ROOT, read


def load(name):
    return json.loads((ROOT / name).read_text())


def calls(name):
    rows = read(ROOT / f"{name}.jsonl")
    d = {r["key"]: r for r in rows}
    assert len(d) == len(rows)
    return d


def paired(first, second):
    win = sum(y and not x for x, y in zip(first, second, strict=True))
    loss = sum(x and not y for x, y in zip(first, second, strict=True))
    return [
        win,
        loss,
        min(
            1,
            2
            * sum(math.comb(win + loss, i) for i in range(min(win, loss) + 1))
            / 2 ** (win + loss),
        ),
    ]


def connect(x, g):
    edges = [parse(x["facts"][i])[::2] for i in g]
    counts = Counter(j for pair in edges for j in pair)
    src = set(ends(x["q"]))

    def key(j):
        a, b = edges[j]
        return (bool(src & {a, b}), counts[b if a in src else a], a in src)

    return max(range(len(g)), key=key)


def support(x, arm, ranks):
    return [
        g[
            (
                connect(x, g)
                if arm == "connect"
                else heuristic(x, g)
                if arm == "rule"
                else ranks[str(x["id"])][k]
            )
        ]
        for k, g in enumerate(x["groups"])
    ]


def maps(cases):
    fixed = calls("fixed")
    nav = calls("navigator")
    original = {r["key"]: r for r in read(Path("routes/calls.jsonl"))}
    arms = {}
    for arm in ["plain", "advice", "auto", "rule", "all", "oracle"]:
        for prefix, d in [
            ("qwen-", original),
            ("", fixed),
            ("low-", fixed if arm in ["all", "oracle"] else nav),
        ]:
            if arm == "oracle" and prefix == "qwen-":
                continue
            name = prefix + arm
            rows = []
            for x in cases[:96]:
                k = f"{x['id']}/{name.removeprefix('qwen-')}/read"
                if k not in d:
                    break
                v = d[k]
                if arm in ("all", "oracle"):
                    assert v["prompt"] == reader(
                        x,
                        [
                            i
                            for g in x["groups"]
                            for i in g
                            if arm == "all" or i in x["support"]
                        ],
                    )
                if prefix == "low-":
                    assert v["prompt"] == fixed[k.replace("low-", "")]["prompt"]
                rows.append(
                    [
                        x["id"],
                        route(v) == x["answer"],
                        all(x["facts"][i] in v["prompt"] for i in x["support"]),
                        route(v),
                        x["answer"],
                    ]
                )
            if len(rows) == 96:
                arms[name] = rows
    stats = {}
    for name, rows in arms.items():
        stats[name] = {
            "correct": sum(r[1] for r in rows),
            "received": sum(r[2] for r in rows),
            "grounded": sum(r[1] and r[2] for r in rows),
            "straight": sum(r[1] for r in rows if r[4][0] == r[4][-1]),
        }
    pairs = {}
    for a, b in [
        ("qwen-all", "qwen-auto"),
        ("all", "auto"),
        ("all", "oracle"),
        ("low-all", "low-oracle"),
        ("all", "low-all"),
        ("plain", "advice"),
    ]:
        pairs[a + " to " + b] = paired(*[[r[1] for r in arms[k]] for k in (a, b)])
    return {"rows": arms, "stats": stats, "pairs": pairs}


def deployment(cases):
    stats = {}
    for study, arms, test in [
        ("prep", ["neutral", "suggested"], cases[96:192]),
        ("label", ["unlabeled", "own", "other"], cases[192:264]),
    ]:
        c = calls(study)
        for arm in arms:
            rows = [c[f"{x['id']}/{arm}/read"] for x in test]
            stats[arm] = [
                sum(route(r) == x["answer"] for x, r in zip(test, rows)),
                sum(
                    all(x["facts"][j] in r["prompt"] for j in x["support"])
                    for x, r in zip(test, rows)
                ),
            ]
    key = load("keys.json")
    for metric, ids in json.loads(
        Path(
            "replication", "repeat-ratings.json" if REPEAT else "ratings.json"
        ).read_text()
    ).items():
        if isinstance(ids, list):
            stats[metric] = dict(
                Counter(key[f"B{i}"].split("/")[0].split("-")[1] for i in ids)
            )
    return stats


def games():
    c = calls("games")
    out = {}
    for task in ["jobs", "paths"]:
        fit = load(task + "-fit.json")
        scores = {}
        for arm in ["plain", "shared", "lead-plain", "lead-shared", "auto", "public"]:
            rows = []
            for i in range(20):
                g = game(task, 70000 + i)
                if arm == "auto":
                    bids = [rank(g, k, fit) for k in (0, 1)]
                elif arm == "public":
                    bids = [
                        sorted(
                            range(len(g.options[k])),
                            key=lambda j, k=k: (
                                g.costs[k][j]
                                + min(
                                    (g.public[1 - k][p] for p in g.legal(k, j)),
                                    default=100,
                                )
                            ),
                        )[:2]
                        for k in (0, 1)
                    ]
                else:
                    bids = [
                        bid(
                            c[
                                f"{task}/{i}/{arm.removeprefix('lead-') if k == i // 2 % 2 else arm}/{k}"
                            ]["response"],
                            len(g.options[k]),
                        )
                        for k in (0, 1)
                    ]
                actual = g.best(bids)[0]
                rows.append(
                    {
                        "offers": bids,
                        "actual": actual,
                        "optimal": g.optimum(),
                        "solved": actual == g.optimum(),
                        "valid": all(bids),
                    }
                )
            scores[arm] = rows
        out[task] = scores
    return out


def extra():
    c = calls("cross")
    old = {r["key"]: r for r in read(Path("routes/cross.jsonl"))}
    correct = Counter()
    for i in range(64):
        fact = old[f"{i}/s/0"]["prompt"].split("recover it: ")[1].split(" The rooms")[0]
        for s, j in itertools.product(range(2), repeat=2):
            r = (old if s == j == 0 else c)[f"{i}/r/{s}/{j}"]
            answer = next(l[0] for l in r["prompt"].splitlines()[-4:] if l[3:] == fact)
            correct[str(s) + str(j)] += (
                r["response"].strip().upper().rstrip(".") == answer
            )
    votes = {}
    for name, path in [("votes", Path("lab")), ("native", ROOT / "lab")]:
        c = calls(name)
        for prefix in ["student-", ""]:
            cases = json.loads((path / (prefix + "cases.json")).read_text())
            responses = [
                {
                    "t": t,
                    "i": i,
                    "condition": a,
                    "reply": c[f"{prefix or 'table'}/{t}/{i}/{a}"]["response"],
                }
                for t, i, a in itertools.product(range(32), range(3), ["error", "raw"])
            ]
            votes[name + "-" + (prefix or "table").strip("-")] = grade(cases, responses)
    return {"cross": correct, "votes": votes}


def programs(cases):
    ranks = load("ranks.json")
    nav = (
        calls("navigator")
        if not REPEAT
        else {r["key"]: r for r in read(Path("runs/k3/navigator.jsonl"))}
    )
    docs = []
    for name in ("auto", "connect", "rule"):
        picks = [support(x, name, ranks) for x in cases]
        flags = [set(a) == set(x["support"]) for a, x in zip(picks, cases)]
        docs.append([name, sum(flags[:96]), sum(flags[264:])])
    labels = [(x["id"], x["answer"]) for x in cases[:96]]
    results = []
    for task, arm, n in itertools.product(
        ["maps", "jobs"], ["fixed", "free", "train"], range(6)
    ):
        key = f"{task}_{arm}_{n}"
        record = {"name": key, "arm": arm, "task": task, "index": n}
        for variant in ["true", "shuffled", "repair"]:
            path = (
                f"outputs/{key}_{variant}.json"
                if variant != "repair"
                else f"repaired/{key}_true.json"
            )
            if variant == "repair" and not (ROOT / path).exists():
                continue
            r = load(path)
            row = {
                "error": r.get("error"),
                "seconds": r.get("cpu_fit"),
                "invalid": r.get("invalid"),
            }
            if "wins" in r:
                row["correct"] = sum(r["wins"][264:] if task == "maps" else r["wins"])
                if task == "maps":
                    picks = r["answers"]
                    row["small"] = sum(r["wins"][:96])
                    row["reader"] = sum(
                        route(nav[f"{xid}/{picks[2 * i]}/{picks[2 * i + 1]}"]) == truth
                        for i, (xid, truth) in enumerate(labels)
                        if min(picks[2 * i : 2 * i + 2]) >= 0
                    )
            record[variant] = row
        results.append(record)
    from design.evaluate import examples, score

    x, y = examples(170000, 1000)
    direct = score(lambda v: v.sum(1).argsort(kind="stable")[:2], x, y)
    base = [int(i[2]) for i in direct]
    groups = []
    for task, arm in itertools.product(["maps", "jobs"], ["fixed", "free", "train"]):
        rs = [r for r in results if r["task"] == task and r["arm"] == arm]
        n = 349 if task == "maps" else 1000
        valid = [r for r in rs if "correct" in r["true"]]
        fixed = [r.get("repair", r["true"]) for r in rs]
        groups.append(
            {
                "task": task,
                "arm": arm,
                "n": n,
                "valid": len(valid),
                "average": sum(r["true"]["correct"] for r in valid) / 6 / n,
                "working": statistics.mean(r["true"]["correct"] for r in valid) / n,
                "shuffled": statistics.mean(r["shuffled"]["correct"] for r in valid)
                / n,
                "reader": sum(r["true"].get("reader", 0) for r in valid) / 6 / 96
                if task == "maps"
                else None,
                "repaired": sum(r.get("correct", 0) for r in fixed) / 6 / n,
                "repaired_valid": sum("correct" in r for r in fixed),
            }
        )
    strong = [
        int(set(support(x, "connect", ranks)) == set(x["support"])) for x in cases[264:]
    ]
    for r in results:
        if "correct" in r["true"]:
            game = r["task"] == "jobs"
            r["paired"] = paired(
                base if game else strong,
                load(f"outputs/{r['name']}_true.json")["wins"][0 if game else 264 :],
            )
    return {
        "baselines": docs,
        "programs": results,
        "groups": groups,
        "sum_rule": sum(base),
    }


def main():
    cases = eligible("test")
    assert len(cases) == 613 and all(map(check, cases))
    data = dict(
        routes=maps(cases),
        deployment=deployment(cases),
        games=games(),
        **({} if REPEAT else extra()),
    )
    if (
        len(calls("navigator")) == (384 if REPEAT else 960)
        and len(list((ROOT / "outputs").glob("*.json"))) == 72
    ):
        data.update(programs(cases))
    data["costs"] = {
        p.stem: [len(rs), round(sum(v["usd"] for v in rs), 7)]
        for p in sorted(ROOT.glob("*.jsonl"))
        if (rs := read(p))
    }
    (ROOT / "results.json").write_text(json.dumps(data, indent=1) + "\n")
    print(
        data["routes"]["stats"],
        data["routes"]["pairs"],
        data["deployment"],
        data.get("cross"),
    )
    print(
        {
            k: [(r["correct"], r["valid"]) for r in v]
            for k, v in data.get("votes", {}).items()
        }
    )
    for task, arms in data["games"].items():
        print(
            task,
            {
                a: [
                    sum(r["solved"] for r in v),
                    sum(r["actual"] is not None for r in v),
                    sum(r["valid"] for r in v),
                ]
                for a, v in arms.items()
            },
        )
    print(data.get("baselines"), data["costs"])
    for r in data.get("programs", []):
        print(
            r["name"],
            r["true"].get("correct"),
            r["shuffled"].get("correct"),
            r["true"]["invalid"],
            r["true"]["seconds"],
        )


if __name__ == "__main__":
    main()
