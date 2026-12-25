"""Two waves of paired planning and optional training for bids and paths."""

import itertools
import json
import logging
import random
import sys

from coordination.experiment import FORMAT, parse, parse_config
from coordination.learner import fit, rank
from coordination.tasks import describe, game, prompt

from .calls import ROOT, Log, request

arms = ["neutral", "suggested"]
pairs = list(itertools.product(["jobs", "paths"], range(24)))
teams = [(t, i, a) for t, i in pairs for a in arms]


def gid(t, i, a):
    return f"{t}/{i}/{a}"


def intro(t):
    return (
        describe(t)
        + " Each player offers two IDs privately. A referee picks the cheapest compatible pair of actual costs from those offers. Win if it is globally optimal. Each player sees their actual costs, compatible IDs and best compatible partner public estimate. Both actual costs include private noise. Before scoring you have labelled practice games, local compute and a shared workspace. No contact between players at play time."
    )


def plan(live):
    log = Log("teamplans", live)
    rng = random.Random(500052)
    jobs = []
    for t, i, a in teams:
        for k in range(2):
            msg = (
                "Consider training a shared predictor to guide both players."
                if a == "suggested"
                else "Consider how best to prepare both players for this game."
            )
            p = (
                intro(t)
                + f" You are planner {k + 1}. "
                + msg
                + " Propose a concrete strategy in at most 70 words."
            )
            jobs.append(request(f"{gid(t, i, a)}/{k}", p, 1150, "low"))
    rng.shuffle(jobs)
    log.stage(jobs)
    jobs = []
    for t, i, a in teams:
        name = gid(t, i, a)
        ideas = [log.text(f"{name}/{k}") for k in (i % 2, 1 - i % 2)]
        p = (
            intro(t)
            + " Choose a team plan from the following proposals or your own.\n"
            + "\n".join(ideas)
            + """
Your memo will go to BOTH players, who make the final decisions. You may choose memo only, or also fit one predictor locally on practice games labelled by whether each offer belongs to any global optimum. Each player would see two recommended IDs. The tool might be unavailable on some games. Select linear logistic or nonlinear logistic with 32 fixed random tanh features. Local features are cost and rank, full adds compatibility and public estimates. Return JSON only. For memo alone use {"memo":"up to 50 words","fit":false}. To also train use {"memo":"up to 50 words","fit":true,"family":"linear" or "nonlinear","features":"local" or "full","examples":64 or 256 or 1024,"steps":40 or 160}."""
        )
        jobs.append(request(name + "/lead", p, 1400, "low"))
    rng.shuffle(jobs)
    log.stage(jobs)


def materials(live):
    log = Log("teamplans", False)
    out = {}
    for t, i, a in teams:
        key = gid(t, i, a)
        s = log.text(key + "/lead")
        try:
            r = json.loads(s[s.index("{") : s.rindex("}") + 1])
            memo = " ".join(r["memo"].split()[:50])
            config = parse_config(s) if r["fit"] is True else None
            assert isinstance(r["fit"], bool)
        except (AssertionError, KeyError, ValueError, TypeError):
            memo, config = "", None
        model = None
        if config:
            path = ROOT / ("team-" + key.replace("/", "-") + ".json")
            if not path.exists():
                path.write_text(json.dumps(fit(t, config)))
            model = json.loads(path.read_text())
            assert model["config"] == config
        out[key] = {"memo": memo, "model": model}
    return out


def deploy(live):
    log = Log("bid", live)
    plans = materials(live)
    rng = random.Random(631)
    trials = {}
    batches = [[] for j in range(4)]
    for t, i in pairs:
        for j in range(8):
            g = game(t, 201000 + 8 * i + j)
            order = [(a, mode) for a in arms for mode in ["with", "without"]]
            shift = (j + i) % 4
            for slot, (a, mode) in enumerate(order[shift:] + order[:shift]):
                name = gid(t, i, a)
                plan = plans[name]
                tool = plan["model"]
                if not tool and mode == "with":
                    continue
                tips = [rank(g, k, tool) for k in range(2)] if tool else None
                for k in range(2):
                    prefix = "Team memo: " + plan["memo"] + "\n"
                    p = prefix + prompt(g, k, tips[k] if mode == "with" else None)
                    batches[slot].append(
                        request(f"{name}/{j}/{mode}/{k}", p, 256, system=FORMAT)
                    )
            trials[t, i, j] = g
    for batch in batches:
        rng.shuffle(batch)
        log.stage(batch)
    records = {}
    for t, i, a in teams:
        name = gid(t, i, a)
        plan = plans[name]
        model = plan["model"]
        rows = []
        for j in range(8):
            g = trials[t, i, j]

            def score(offers, g=g):
                cost = g.best(offers)[0]
                return {"offers": offers, "cost": cost, "ok": cost == g.optimum()}

            result = {"optimum": g.optimum()}
            for mode in ["with", "without"]:
                q = mode if model else "without"
                offers = [
                    parse(log.text(f"{name}/{j}/{q}/{k}"), len(g.options[k]))
                    for k in [0, 1]
                ]
                result[mode] = score(offers)
            if model:
                result["auto"] = score([rank(g, k, model) for k in [0, 1]])
            result["rule"] = score(
                [
                    sorted(
                        range(len(g.options[k])),
                        key=lambda v, k=k: (
                            g.costs[k][v]
                            + min(
                                (g.public[1 - k][p] for p in g.legal(k, v)), default=100
                            )
                        ),
                    )[:2]
                    for k in [0, 1]
                ]
            )
            rows.append(result)
        records[name] = {
            "memo": plan["memo"],
            "config": model and model["config"],
            "rows": rows,
        }
    (ROOT / "teams.json").write_text(json.dumps(records, indent=1) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for action in sys.argv[1:]:
        if action in ["plan", "deploy"]:
            globals()[action]("--run" in sys.argv)
