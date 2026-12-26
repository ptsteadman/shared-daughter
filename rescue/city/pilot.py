"""Small isolated Bedrock calibration on recorded simulator outcomes. Default replay only."""

import concurrent.futures as cf
import fcntl
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

from nextstudy.collect import client
from nextstudy.plan import reserve
from replication.calls import MODEL, price, request

HERE = Path(__file__).resolve().parent
CAP = 3
SEEDS = [3, 4, 5]
ARMS = ["solo", "tip", "pooled", "exact"]


def read(folder):
    worlds = {}
    with (folder / "logs/kernel-out.log").open() as stream:
        for line in stream:
            if line.startswith("CIV "):
                _, t, id, hp, d, b, *_ = line.split()
                t = int(t)
                if t in (10, 40, 70):
                    worlds.setdefault(t, {})[int(id)] = (int(hp), int(d), int(b))
    assert all(len(worlds[t]) == 100 for t in (10, 40, 70))
    return worlds


def cases(seed, worlds):
    rng = random.Random(seed + 8927)
    ids = sorted(k for k, (hp, d, b) in worlds[40].items() if hp > 0 and d > 0)
    assert len(ids) >= 8

    def record(k):
        hp, d, b = worlds[40][k]
        return [worlds[10][k][0], hp, d, b]

    for i in range(8):
        selected = rng.sample(ids, 8)
        actual = [worlds[40][k][0] - worlds[70][k][0] for k in selected]
        yield {
            "id": f"{seed}/{i}",
            "seed": seed,
            "pool": len(ids),
            "records": [record(k) for k in selected],
            "loss": [x + y for x, y in zip(actual[:4], actual[4:])],
        }


def rounded(row):
    a, b, c, d = row
    return [
        ((a + 500) // 1000) * 1000,
        ((b + 500) // 1000) * 1000,
        ((c + 25) // 50) * 50,
        d,
    ]


def job(case, arm, tip=None):
    rows = case["records"]
    if arm != "exact":
        rows = list(map(rounded, rows))
    prompt = """RoboCup Rescue simulator forecasting game. Each of four teams A B C D monitors two simulated characters. Choose the team whose pair will lose the greatest TOTAL number of hit points from tick 40 to tick 70 without rescue. HP cannot go below zero. Damage points reduce HP each tick and can increase over time. All eight characters are alive and taking damage at tick 40. Each record is [HP at tick 10, HP at tick 40, damage per tick at 40, buriedness at 40]. """
    prompt += (
        "Values are exact."
        if arm == "exact"
        else "HP is rounded to nearest 1000 and damage to nearest 50, so zero can hide small damage."
    )
    half = arm in ("solo", "tip", "sender")
    prompt += (
        " You see one member per pair." if half else " You see both members per pair."
    )
    if arm == "sender":
        prompt += (
            " Send the letter of the team likely to lose most HP on your side alone."
        )
    if arm == "tip":
        prompt += (
            " Your teammate sees just the other member of each pair. Their pick for the largest loss on their side is "
            + tip
            + "."
        )
    for i, label in enumerate("ABCD"):
        line = (
            [rows[i + 4]]
            if arm == "sender"
            else [rows[i]]
            if half
            else [rows[i], rows[i + 4]]
        )
        prompt += "\n" + label + " " + str(line)
    prompt += "\nReturn exactly one letter A, B, C or D."
    return request(case["id"] + "/" + arm, prompt, 750, "low")


def parse(text):
    s = text.strip().rstrip(".").upper()
    return s if re.fullmatch("[ABCD]", s) else None


def score(cases, log):
    result = []
    for c in cases:
        key = c["id"]
        truth = c["loss"]
        best = max(truth)
        choices = {a: parse(log[key + "/" + a]["answer"]) for a in ["sender", *ARMS]}
        for mode in ["solo", "pooled", "exact"]:
            rows = c["records"] if mode == "exact" else list(map(rounded, c["records"]))
            estimates = [min(hp, 30 * d) for old, hp, d, b in rows]
            values = [
                estimates[i] + (0 if mode == "solo" else estimates[i + 4])
                for i in range(4)
            ]
            choices["rule_" + mode] = "ABCD"[values.index(max(values))]
        result.append({"id": key, "loss": truth, "choices": choices, "best": best})
    return result


def run(cases, live):
    jobs = [job(c, a, "A") for c in cases for a in ["sender", *ARMS]]
    bound = sum(map(reserve, jobs))
    print("Requests", len(jobs), "max reserved", round(bound, 3), flush=True)
    if bound > CAP:
        raise ValueError("over cap")
    ledger = HERE / "calibration.jsonl"
    if not live and not ledger.exists():
        return
    send = client() if live else None
    with ledger.open("a+" if live else "r") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.seek(0)
        log = {}
        pending = set()
        for line in f:
            r = json.loads(line)
            key = r["job"]["key"]
            if "answer" in r:
                pending.remove(key)
                log[key] = r
            else:
                pending.add(key)
        if pending:
            raise RuntimeError("Unresolved requests")

        def write(row):
            f.write(json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())

        def batch(group):
            todo = []
            for j in group:
                if j["key"] in log:
                    if j != log[j["key"]]["job"]:
                        raise ValueError("changed job")
                else:
                    todo.append(j)
            if not todo:
                return
            if not live:
                raise ValueError("missing outputs")
            for i in range(0, len(todo), 6):
                requests = todo[i : i + 6]
                if (
                    sum(r["usd"] for r in log.values()) + sum(map(reserve, requests))
                    > CAP
                ):
                    raise RuntimeError("budget")
                with cf.ThreadPoolExecutor(6) as pool:
                    active = {}
                    for j in requests:
                        write({"job": j, "reservation": reserve(j)})
                        active[pool.submit(send, j)] = j
                    errors = []
                    for fut in cf.as_completed(active):
                        j = active[fut]
                        if fut.exception():
                            errors.append(fut.exception())
                            continue
                        tokens, answer, stop = fut.result()
                        row = {
                            "job": j,
                            "tokens": tokens,
                            "answer": answer,
                            "stop": stop,
                            "usd": price(MODEL, *tokens),
                        }
                        write(row)
                        log[j["key"]] = row
                    print(
                        len(log),
                        round(sum(r["usd"] for r in log.values()), 4),
                        flush=True,
                    )
                    if errors:
                        raise errors[0]

        rng = random.Random(2701)
        first = [job(c, "sender") for c in cases]
        rng.shuffle(first)
        batch(first)
        group = []
        for c in cases:
            tip = parse(log[c["id"] + "/sender"]["answer"]) or "unavailable"
            group.extend(job(c, a, tip) for a in ARMS)
        rng.shuffle(group)
        batch(group)
        rows = score(cases, log)
        print(Counter(r["stop"] for r in log.values()))
        for a in rows[0]["choices"]:
            print(
                a,
                sum(
                    r["choices"][a] is not None
                    and r["loss"]["ABCD".index(r["choices"][a])] == r["best"]
                    for r in rows
                ),
            )
        if len(rows) == 24:
            (HERE / "outcomes.json").write_text(
                json.dumps(
                    {
                        "cases": rows,
                        "calls": len(log),
                        "usd": sum(r["usd"] for r in log.values()),
                    },
                    indent=2,
                )
                + "\n"
            )


if __name__ == "__main__":
    file = HERE / "scenarios.json"
    if "--extract" in sys.argv:
        all_cases = [
            c
            for seed, name in zip(SEEDS, ["montidle", "mont4", "mont5"])
            for c in cases(seed, read(Path("../bench") / name))
        ]
        with file.open("x") as f:
            json.dump(all_cases, f, indent=2)
    run(json.loads(file.read_text()), "--run" in sys.argv)
