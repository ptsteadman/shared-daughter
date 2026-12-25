"""Fresh, stateless Bedrock Converse calls. No hidden conversation between roles."""

import argparse
import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from data import check, ends, parse, sample

MODEL = "qwen.qwen3-next-80b-a3b"
LOG = Path("calls.jsonl")


def sender(x, g, advice=None):
    return (
        "You are one of two scouts with private partial maps. Exactly one of your facts "
        "is needed for this two-step route. The other scout has the other step. "
        "Choose the fact most likely to help the navigator. It will be sent verbatim. "
        "Reply with its number only.\n"
        + x["q"]
        + "\n"
        + "\n".join(f"{i + 1}. {x['facts'][j]}" for i, j in enumerate(g))
        + (
            ""
            if advice is None
            else f"\nShared relevance predictor recommends fact {advice + 1}. Use your judgment."
        )
    )


def reader(x, ids):
    return (
        "You are the navigator. Follow these map facts. The route takes exactly two steps. "
        "Reply only with two compass initials separated by a comma, using n,s,e,w. "
        "For example: n,e.\n" + "\n".join(x["facts"][i] for i in ids) + "\n" + x["q"]
    )


def heuristic(x, g):
    # Endpoint incidence. Break ties by the presented order.
    return max(
        range(len(g)),
        key=lambda i: len(set(parse(x["facts"][g[i]])[::2]) & set(ends(x["q"]))),
    )


def pick(row):
    s = row["response"].strip().rstrip(".")
    if s not in ("1", "2", "3") or int(s) > len(row["indices"]):
        return None
    return row["indices"][int(s) - 1]


def route(row):
    return re.sub(r"\s+", "", row["response"].lower()).rstrip(".")


def logs():
    return [json.loads(s) for s in LOG.read_text().splitlines()] if LOG.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["base", "assisted"])
    ap.add_argument("--run", action="store_true")
    opts = ap.parse_args()
    stories = sample()
    assert len(stories) == 96 and all(check(x) for x in stories)
    old = logs()
    cache = {r["key"]: r for r in old}
    assert len(old) == len(cache)
    if opts.run:
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["AWS_REGION"],
            config=Config(
                retries={"total_max_attempts": 2, "mode": "standard"}, read_timeout=45
            ),
        )

    def invoke(job):
        key, prompt, indices = job
        reply = client.converse(
            modelId=MODEL,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 12, "temperature": 0.0},
        )
        usage = reply["usage"]
        return {
            "key": key,
            "prompt": prompt,
            "indices": indices,
            "model": MODEL,
            "response": "".join(
                c.get("text", "") for c in reply["output"]["message"]["content"]
            ),
            "tokens": [usage["inputTokens"], usage["outputTokens"]],
            "stop": reply["stopReason"],
        }

    def stage(jobs):
        pending = []
        for key, prompt, ids in jobs:
            if key in cache:
                assert cache[key]["prompt"] == prompt and cache[key]["indices"] == ids
            else:
                pending.append((key, prompt, ids))
        print(len(pending), "new calls", flush=True)
        if not opts.run:
            return
        with ThreadPoolExecutor(max_workers=3) as pool, LOG.open("a") as f:
            for r in pool.map(invoke, pending):
                cache[r["key"]] = r
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
                if len(cache) % 50 == 0:
                    print(len(cache), "completed", flush=True)

    methods = ["plain", "rule", "all"] if opts.phase == "base" else ["advice", "auto"]
    if opts.phase == "assisted":
        preds = json.loads(Path("ranks.json").read_text())
    jobs = []
    for x in stories:
        for k, g in enumerate(x["groups"]):
            adv = None if opts.phase == "base" else preds[str(x["id"])][k]
            jobs.append((f"{x['id']}/{methods[0]}/{k}", sender(x, g, adv), g))
    stage(jobs)
    if not opts.run and not all(key in cache for key, _, _ in jobs):
        return
    jobs = []
    for x in stories:
        for m in methods:
            ids = []
            for k, g in enumerate(x["groups"]):
                if m == "rule":
                    i = g[heuristic(x, g)]
                elif m == "auto":
                    i = g[preds[str(x["id"])][k]]
                elif m == "all":
                    ids.extend(g)
                    continue
                else:
                    i = pick(cache[f"{x['id']}/{m}/{k}"])
                if i is not None:
                    ids.append(i)
            jobs.append((f"{x['id']}/{m}/read", reader(x, ids), ids))
    random.Random(601).shuffle(jobs)
    stage(jobs)


if __name__ == "__main__":
    main()
