"""Cross-play: two hosted model IDs, same messages for both receivers."""

import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from data import parse, sample
from run import MODEL

models = [MODEL, "mistral.ministral-3-3b-instruct"]
log = Path("cross.jsonl")
rows = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
cache = {r["key"]: r for r in rows}
assert len(rows) == len(cache)
running = "--run" in sys.argv
if running:
    import boto3
    from botocore.config import Config

    client = boto3.client(
        "bedrock-runtime",
        region_name=os.environ["AWS_REGION"],
        config=Config(retries={"total_max_attempts": 2}),
    )


def invoke(job):
    key, model, prompt = job
    reply = client.converse(
        modelId=model,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 12, "temperature": 0.0},
    )
    u = reply["usage"]
    return {
        "key": key,
        "model": model,
        "prompt": prompt,
        "response": "".join(
            c.get("text", "") for c in reply["output"]["message"]["content"]
        ),
        "tokens": [u["inputTokens"], u["outputTokens"]],
        "stop": reply["stopReason"],
    }


def stage(jobs):
    todo = []
    for key, m, p in jobs:
        if key in cache:
            assert (cache[key]["model"], cache[key]["prompt"]) == (m, p)
        else:
            todo.append((key, m, p))
    if not todo:
        return
    if not running:
        raise RuntimeError("incomplete replay, use --run for paid calls")
    with ThreadPoolExecutor(max_workers=3) as pool, log.open("a") as f:
        for r in pool.map(invoke, todo):
            cache[r["key"]] = r
            f.write(json.dumps(r) + "\n")
            f.flush()
            if len(cache) % 48 == 0:
                print("completed", len(cache), flush=True)


def clean(s):
    return re.sub("[^A-Za-z]", "", s).upper()[:4] or "?"


universe = "bathroom, bedroom, garden, hallway, kitchen and office"
directions = ["north", "south", "east", "west"]
# One distinct map fact per item, without using question answers.
r = random.Random(58281)
facts = list(dict.fromkeys(f for x in sample() for f in x["facts"]))
r.shuffle(facts)
facts = facts[:64]
assert len(facts) == 64
stage(
    [
        (
            f"{i}/s/{s}",
            m,
            f"Compress this map fact so another agent can recover it: {fact} The rooms are {universe}. Send at most FOUR letters, no explanation. You have no agreed code. Only your first four letters will reach the other agent.",
        )
        for i, fact in enumerate(facts)
        for s, m in enumerate(models)
    ]
)
jobs = []
gold = []
for i, fact in enumerate(facts):
    a, d, b = parse(fact)
    # Distractors hold the room pair fixed and vary the directed relation.
    options = directions.copy()
    r.shuffle(options)
    gold.append("ABCD"[options.index(d)])
    for s in range(2):
        text = clean(cache[f"{i}/s/{s}"]["response"])
        prompt = (
            f"An agent sent a compressed map fact using up to four letters: {text}. The rooms are {universe}. You have no agreed code. Which meaning did the agent intend? Reply only A, B, C or D.\n"
            + "\n".join(
                f"{letter}. The {a} is {direction} of the {b}."
                for letter, direction in zip("ABCD", options)
            )
        )
        for j, m in enumerate(models):
            jobs.append((f"{i}/r/{s}/{j}", m, prompt))
r.shuffle(jobs)
stage(jobs)
correct = {}
valid = 0
for i in range(len(facts)):
    for s in range(2):
        for j in range(2):
            out = cache[f"{i}/r/{s}/{j}"]["response"].strip().upper().rstrip(".")
            valid += int(out in list("ABCD"))
            correct[i, s, j] = int(out == gold[i])
scores = [
    [sum(correct[i, s, j] for i in range(64)) for j in range(2)] for s in range(2)
]
delta = [
    (correct[i, 0, 0] + correct[i, 1, 1] - correct[i, 1, 0] - correct[i, 0, 1]) / 2
    for i in range(64)
]
boot = sorted(sum(r.choices(delta, k=64)) / 64 for _ in range(10000))
print(
    models,
    scores,
    "valid",
    valid,
    "matched minus crossed",
    sum(delta) / 64,
    "paired interval",
    boot[249],
    boot[9749],
)
print(
    "identical sender codes",
    sum(
        clean(cache[f"{i}/s/0"]["response"]) == clean(cache[f"{i}/s/1"]["response"])
        for i in range(64)
    ),
)
for i in range(5):
    print(facts[i], *[clean(cache[f"{i}/s/{s}"]["response"]) for s in range(2)])
