"""Short-answer replications, using the previously published case definitions."""

import json
import logging
import random
import re
import sys
from pathlib import Path

from deploy import schedule, scout
from run import pick, reader

from coordination.experiment import FORMAT, parse, parse_config
from coordination.learner import fit, rank
from coordination.tasks import game, lead_prompt, prompt

from .calls import QWEN, ROOT, Log, read, request


def votes(live):
    log = Log("votes", live)
    jobs = []
    for name in ("student-", ""):
        rows = json.loads(Path("lab/" + name + "decisions.json").read_text())["results"]
        for v in rows:
            jobs.append(
                request(
                    f"{name or 'table'}/{v['t']}/{v['i']}/{v['condition']}", v["prompt"]
                )
            )
    random.Random(48).shuffle(jobs)
    log.stage(jobs)


def cross(live):
    log = Log("cross", live)
    old = {r["key"]: r for r in read(Path("routes/cross.jsonl"))}
    log.stage([request(f"{i}/s/1", old[f"{i}/s/0"]["prompt"]) for i in range(64)])
    jobs = []
    for i in range(64):
        original = old[f"{i}/r/0/0"]["prompt"]
        new = re.sub("[^A-Za-z]", "", log.text(f"{i}/s/1")).upper()[:4] or "?"
        p = re.sub(
            r"(letters: )[^.]*", lambda m, new=new: m[1] + new, original, count=1
        )
        jobs.extend(
            [
                request(f"{i}/r/0/1", original),
                request(f"{i}/r/1/1", p),
                request(f"{i}/r/1/0", p, 12, model=QWEN),
            ]
        )
    random.Random(540).shuffle(jobs)
    log.stage(jobs)


def games(live):
    log = Log("games", live)
    recipes = {
        r["key"]: parse_config(r["response"]) for r in read(ROOT / "recipe.jsonl")
    }
    rng = random.Random(5577)
    trials = []
    for t in ["jobs", "paths"]:
        path = ROOT / (t + "-fit.json")
        if not path.exists():
            path.write_text(json.dumps(fit(t, recipes[t])))
        model = json.loads(path.read_text())
        assert model["config"] == recipes[t]
        for i in range(20):
            g = game(t, 70000 + i)
            tips = [rank(g, k, model) for k in [0, 1]]
            trials.append((t, i, g, tips))
    for lead in (False, True):
        for slot in (0, 1):
            jobs = []
            for t, i, g, tips in trials:
                w = i // 2 % 2
                arm = ["plain", "shared"][(i + slot) % 2]
                for k in [1 - w] if lead else [0, 1]:
                    h = tips[k] if arm == "shared" else None
                    if lead:
                        worker = parse(
                            log.text(f"{t}/{i}/{arm}/{w}"), len(g.options[w])
                        )
                        p = lead_prompt(g, k, h, worker)
                    else:
                        p = prompt(g, k, h)
                    jobs.append(
                        request(
                            f"{t}/{i}/{'lead-' if lead else ''}{arm}/{k}",
                            p,
                            256,
                            system=FORMAT,
                        )
                    )
            rng.shuffle(jobs)
            log.stage(jobs)


def deploy(live, study):
    log = Log(study, live)
    cases, orders = schedule(study)
    assets = (
        {r["key"]: r["response"] for r in read(ROOT / "plans.jsonl")},
        json.loads((ROOT / "fits.json").read_text()) if study == "prep" else {},
        json.loads(Path("routes/label-ranks.json").read_text()),
    )
    for slot in range(len(orders[0])):
        jobs = []
        for i, x in enumerate(cases):
            arm = orders[i][slot]
            for k in [0, 1]:
                p, _ = scout(study, arm, x, i, k, assets)
                jobs.append(request(f"{x['id']}/{arm}/{k}", p))
        log.stage(jobs)
        jobs = []
        for i, x in enumerate(cases):
            arm = orders[i][slot]
            ids = [
                pick({"indices": g, "response": log.text(f"{x['id']}/{arm}/{k}")})
                for k, g in enumerate(x["groups"])
            ]
            jobs.append(
                request(
                    f"{x['id']}/{arm}/read",
                    reader(x, [v for v in ids if v is not None]),
                )
            )
        log.stage(jobs)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for s in sys.argv[1:]:
        if s in ("label", "prep"):
            deploy("--run" in sys.argv, s)
        elif s in ("votes", "games", "cross"):
            globals()[s]("--run" in sys.argv)
