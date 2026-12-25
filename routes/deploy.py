"""Paired deployment. Each call is stateless. No model output is executed as code."""

import itertools
import json
import random
import sys
from pathlib import Path

from cost import total
from prep import SEED, eligible, heldout, invoke_all
from run import pick, reader, sender

labels = {
    "own": "Your team trained this predictor.",
    "other": "Another team trained this predictor.",
    "unlabeled": "",
}


def schedule(study):
    rng = random.Random(SEED + 95)
    if study == "prep":
        cases = heldout()
        orders = [
            ["neutral", "suggested"]
            if (j // 8 + j % 8) % 2 == 0
            else ["suggested", "neutral"]
            for j in range(96)
        ]
    else:
        cases = eligible("test")[192:264]
        orders = list(itertools.permutations(labels)) * 12
        rng.shuffle(orders)
    assert len(cases) == len(orders)
    return cases, orders


def materials():
    return (
        {
            r["id"]: r["text"]
            for r in map(json.loads, Path("plans.jsonl").read_text().splitlines())
        },
        json.loads(Path("team-fits.json").read_text()),
        json.loads(Path("label-ranks.json").read_text()),
    )


def scout(study, arm, x, index, k, assets):
    plans, fits, ranks = assets
    prefix = ""
    if study == "prep":
        team = f"{index // 8}-{arm}"
        memo = " ".join(plans[team + "/lead"].split()[:70])
        prefix = "Your team's preparation memo: " + memo + "\n"
        adv = fits[team]["ranks"][str(x["id"])][k] if team in fits else None
        if adv is None:
            prefix += "No trained tool is available. Use your judgment.\n"
    else:
        adv = ranks[str(x["id"])][k]
    p = prefix + sender(x, x["groups"][k], adv)
    if study == "label" and labels[arm]:
        p += " " + labels[arm]
    return p, adv


def run(study):
    cases, orders = schedule(study)
    file = Path(study + "-eval.jsonl")
    assets = materials()
    outputs = {}

    def request(jobs):
        for n in range(0, len(jobs), 24):
            block = jobs[n : n + 24]
            if "--run" in sys.argv and total() >= 0.12:
                raise RuntimeError("Local estimated spend guard reached")
            outputs.update(invoke_all(block, file, 12, 0))

    # Each round finishes before the next starts. For every map, all roles in
    # one arm finish before the next arm, and each arm runs first equally often.
    for slot in range(len(orders[0])):
        jobs = []
        for i, x in enumerate(cases):
            arm = orders[i][slot]
            for k in range(2):
                p, _ = scout(study, arm, x, i, k, assets)
                jobs.append((f"{x['id']}/{arm}/{k}", p))
        request(jobs)
        jobs = []
        for i, x in enumerate(cases):
            arm = orders[i][slot]
            ids = []
            for k, g in enumerate(x["groups"]):
                val = pick(
                    {"response": outputs[f"{x['id']}/{arm}/{k}"]["text"], "indices": g}
                )
                if val is not None:
                    ids.append(val)
            jobs.append((f"{x['id']}/{arm}/read", reader(x, ids)))
        request(jobs)
        print(study, slot + 1, "total estimate", total(), flush=True)


if __name__ == "__main__":
    run("prep")
    run("label")
