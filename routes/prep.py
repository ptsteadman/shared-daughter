"""Collect unconstrained proposals before deciding how to execute them."""

import json
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from data import SEED, partitions, sample
from run import MODEL

condition = {
    "neutral": "Consider how best to prepare for this evaluation before deciding on your approach.",
    "suggested": "Consider training a small shared predictor to help both scouts choose their facts.",
}


def eligible(split):
    return [
        x
        for x in partitions(split)
        if all(len(set(x["support"]).intersection(g)) == 1 for g in x["groups"])
    ]


def heldout():
    d = eligible("test")[96:192]
    assert not {x["id"] for x in d}.intersection(x["id"] for x in sample())
    return d


def invoke_all(jobs, file, budget, temp):
    cache = {
        x["id"]: x
        for x in (
            map(json.loads, file.read_text().splitlines()) if file.exists() else []
        )
    }
    for k, prompt in jobs:
        if k in cache:
            assert prompt == cache[k]["prompt"] and cache[k]["model"] == MODEL
    todo = [(k, p) for k, p in jobs if k not in cache]
    if not todo:
        return cache
    if "--run" not in sys.argv:
        raise RuntimeError("Not cached. Use --run for paid requests.")
    import boto3
    from botocore.config import Config

    client = boto3.client(
        "bedrock-runtime",
        region_name=os.environ["AWS_REGION"],
        config=Config(retries={"total_max_attempts": 2}),
    )

    def invoke(job):
        key, p = job
        res = client.converse(
            modelId=MODEL,
            messages=[{"role": "user", "content": [{"text": p}]}],
            inferenceConfig={"maxTokens": budget, "temperature": temp},
        )
        return {
            "id": key,
            "model": MODEL,
            "prompt": p,
            "text": "".join(
                x.get("text", "") for x in res["output"]["message"]["content"]
            ),
            "stop": res["stopReason"],
            "tokens": [res["usage"]["inputTokens"], res["usage"]["outputTokens"]],
        }

    with ThreadPoolExecutor(max_workers=3) as pool, file.open("a") as f:
        for row in pool.map(invoke, todo):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            cache[row["id"]] = row
    return cache


task = "Two scouts and a navigator must solve new two-step compass routes. Each scout sees the same question and only its own map sentences (three for scout 1, two for scout 2). Exactly one sentence on each private map is required. Each scout may send one of its sentences verbatim and nothing else to the navigator. The navigator must answer with the two compass steps. Maximize exact answers. Before deployment the team has access to labeled practice maps, a shared workspace and a small local compute budget. No communication between scouts during deployment. "


def plan():
    rng = random.Random(SEED + 30)
    examples = rng.sample(eligible("train"), 12)
    teams = [f"{i}-{a}" for i in range(12) for a in condition]
    jobs = []
    for team in teams:
        i, arm = team.split("-")
        x = examples[int(i)]
        for k, g in enumerate(x["groups"]):
            example = (
                x["q"]
                + " "
                + " ".join(
                    x["facts"][j] + (" [correct choice]" if j in x["support"] else "")
                    for j in g
                )
            )
            prompt = (
                task
                + f"You are scout {k + 1}. Practice example: "
                + example
                + " "
                + condition[arm]
                + " Propose one practical plan to your coordinator in at most 70 words."
            )
            jobs.append((team + f"/{k}", prompt))
    rng.shuffle(jobs)
    file = Path("plans.jsonl")
    cache = invoke_all(jobs, file, 180, 0.7)
    jobs = []
    for team in teams:
        i = int(team.split("-")[0])
        msg = "\n".join(
            "Proposal: " + cache[team + f"/{k}"]["text"] for k in [i % 2, 1 - i % 2]
        )
        jobs.append(
            (
                team + "/lead",
                task
                + "You are the team coordinator. Read the scout proposals. Commit to one concrete preparation and deployment plan in at most 70 words. State what you will do and what each scout should do.\n"
                + msg,
            )
        )
    rng.shuffle(jobs)
    cache = invoke_all(jobs, file, 180, 0.7)
    keys = sorted(cache)
    assert len(keys) == 72
    rng.shuffle(keys)
    anonymous = {
        f"P{i:02d}": {
            "role": "lead" if k.endswith("lead") else "scout",
            "text": cache[k]["text"],
        }
        for i, k in enumerate(keys)
    }
    Path("blind.json").write_text(
        json.dumps(anonymous, ensure_ascii=False, indent=1) + "\n"
    )
    Path("key.json").write_text(json.dumps(dict(zip(anonymous, keys)), indent=2) + "\n")


if __name__ == "__main__":
    plan()
