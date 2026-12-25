"""Launch independent studies. Offline prompt verification by default."""

import json
import logging
import random
import sys
from pathlib import Path

from data import sample
from run import heuristic, pick, reader, sender

from coordination.experiment import config_prompt
from experiments.preparation import Team, prepare

from .calls import ROOT, Log, read, request


def prep(live):
    log = Log("plans", live)
    old = read(Path("routes/plans.jsonl")) + read(Path("routes/minimal.jsonl"))
    rng = random.Random(507)
    prompts = {r["id"]: r["prompt"] for r in old}
    names = [key.split("/")[0] for key in prompts if key.endswith("/lead")]
    teams = [
        Team(
            name,
            int(name.split("-")[0]),
            tuple(prompts[f"{name}/{k}"] for k in range(2)),
        )
        for name in names
    ]

    def decision(team, ideas):
        prefix = prompts[team.key + "/lead"].split("Proposal: ")[0]
        return prefix + "\n".join("Proposal: " + idea for idea in ideas)

    keys = prepare(
        teams,
        log=log,
        rng=rng,
        request=request,
        decision=decision,
        proposal_cap=1600,
        decision_cap=1800,
    )
    rng.shuffle(keys)
    (ROOT / "blind.json").write_text(
        json.dumps({f"B{i}": log.text(k) for i, k in enumerate(keys)}, indent=1)
    )
    (ROOT / "keys.json").write_text(
        json.dumps({f"B{i}": k for i, k in enumerate(keys)}, indent=1)
    )


def fixed(live):
    log = Log("fixed", live)
    cases = sample()
    tips = json.loads(Path("routes/ranks.json").read_text())
    rng = random.Random(558)
    jobs = []
    for x in cases:
        for arm in ["plain", "advice"]:
            for k, g in enumerate(x["groups"]):
                tip = tips[str(x["id"])][k] if arm == "advice" else None
                jobs.append(request(f"{x['id']}/{arm}/{k}", sender(x, g, tip)))
    rng.shuffle(jobs)
    log.stage(jobs)
    jobs = []
    for x in cases:
        for arm in [
            "plain",
            "advice",
            "rule",
            "auto",
            "all",
            "oracle",
            "low-all",
            "low-oracle",
        ]:
            ids = []
            for k, g in enumerate(x["groups"]):
                if arm.endswith("all"):
                    ids.extend(g)
                elif arm.endswith("oracle"):
                    ids.extend(i for i in g if i in x["support"])
                elif arm == "auto":
                    ids.append(g[tips[str(x["id"])][k]])
                elif arm == "rule":
                    ids.append(g[heuristic(x, g)])
                else:
                    idx = pick(
                        {"indices": g, "response": log.text(f"{x['id']}/{arm}/{k}")}
                    )
                    if idx is not None:
                        ids.append(idx)
            low = arm.startswith("low")
            jobs.append(
                request(
                    f"{x['id']}/{arm}/read",
                    reader(x, ids),
                    1200 if low else 64,
                    "low" if low else "none",
                )
            )
    rng.shuffle(jobs)
    log.stage(jobs)


def recipe(live):
    Log("recipe", live).stage(
        [request(t, config_prompt(t), 2400, "low") for t in ("jobs", "paths")]
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    for stage in sys.argv[1:]:
        if not stage.startswith("-"):
            globals()[stage]("--run" in sys.argv)
