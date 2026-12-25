"""Run and resume a small paid experiment. Offline review is the default."""

import argparse
import itertools
import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .tasks import TASKS, describe, game, lead_prompt, prompt

DIR = Path("runs/coordination")
MODELS = {"deepseek": "deepseek.v3.2", "kimi": "moonshotai.kimi-k2.5"}
PRICES = {"deepseek": (0.62, 1.85), "kimi": (0.6, 3), "k3": (3.30, 16.50)}
N = 20
FORMAT = "You are a strict numeric API. Output a single CSV record containing two integer IDs, e.g. 4,3. No explanation. No analysis. Never write words."


def config_prompt(task):
    return (
        describe(task)
        + ' Two private parties submit two offers each. Minimize total actual cost of a compatible pair. Costs have a known public estimate plus private noise. You configure one small predictor for both parties. Archived practice games identify which offers are part of a globally cheapest feasible pair. Choose the training recipe. Family: linear logistic or nonlinear logistic with 32 fixed random tanh features. Features: local (own cost above minimum and rank) or full (adds compatible fraction, public costs, estimated combined cost). More examples and steps cost local compute. Use only these choices. Reply with JSON only: {"family":"linear" or "nonlinear","features":"local" or "full","examples":64 or 256 or 1024,"steps":40 or 160,"reason":"one short sentence"}.'
    )


def parse_config(text):
    # One archived reply had a stray quote after numeric 160. Keep raw output intact.
    text = text.replace('"steps":160",', '"steps":160,')
    c = json.loads(text[text.index("{") : text.rindex("}") + 1])
    for field, choices in [
        ("family", ("linear", "nonlinear")),
        ("features", ("local", "full")),
        ("examples", (64, 256, 1024)),
        ("steps", (40, 160)),
    ]:
        if c[field] not in choices:
            raise ValueError(c)
    return {k: c[k] for k in ("family", "features", "examples", "steps")}


def parse(text, n):
    m = re.fullmatch(r"\s*\[?\s*(\d+)\s*[, ]\s*(\d+)\s*\]?\s*\.?\s*", text)
    out = list(map(int, m.groups())) if m else []
    return out if len(set(out)) == 2 and max(out) < n else []


def cost(row):
    return sum(a * b / 1e6 for a, b in zip(PRICES[row["provider"]], row["usage"]))


def main():
    from .learner import fit, rank

    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args()
    apath = DIR / "pilot.jsonl"
    pilot = (
        [json.loads(l) for l in apath.read_text().splitlines()]
        if apath.exists()
        else []
    )
    path = DIR / "calls.jsonl"
    rows = (
        [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
    )
    rows += [r for r in pilot if r["key"].count("/") == 1]
    cache = {r["key"]: r for r in rows}
    assert len(cache) == len(rows)
    if args.run:
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["AWS_REGION"],
            config=Config(retries={"total_max_attempts": 2}, read_timeout=90),
        )

    def send(j):
        key, name, p, cap = j
        bidding = key.count("/") > 1
        r = client.converse(
            **({"system": [{"text": FORMAT}]} if bidding else {}),
            modelId=MODELS[name],
            messages=[{"role": "user", "content": [{"text": p}]}],
            inferenceConfig={
                "maxTokens": cap,
                **({"temperature": 0.1} if bidding else {}),
            },
        )
        u = r["usage"]
        return {
            "key": key,
            "format": FORMAT if bidding else None,
            "provider": name,
            "model": MODELS[name],
            "prompt": p,
            "cap": cap,
            "response": "".join(
                i.get("text", "") for i in r["output"]["message"]["content"]
            ),
            "usage": [u["inputTokens"], u["outputTokens"]],
            "stop": r["stopReason"],
        }

    def stage(jobs):
        pending = []
        for job in jobs:
            k, m, p, cap = job
            if k in cache:
                assert (
                    cache[k]["prompt"] == p
                    and cache[k]["model"] == MODELS[m]
                    and cache[k]["cap"] == cap
                    and (k.count("/") == 1 or cache[k]["format"] == FORMAT)
                )
            else:
                pending.append(job)
        if pending and not args.run:
            raise RuntimeError("missing calls, use --run for metered inference")
        for b in range(0, len(pending), 12):
            if (
                sum(map(cost, cache.values()))
                + sum(cost(r) for r in pilot if r["key"].count("/") > 1)
                >= 0.75
            ):
                raise RuntimeError("Estimated cost limit")
            with ThreadPoolExecutor(max_workers=3) as pool, path.open("a") as f:
                for rec in pool.map(send, pending[b : b + 12]):
                    cache[rec["key"]] = rec
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f.flush()
            print(
                len(cache),
                "estimated USD",
                round(sum(map(cost, cache.values())), 5),
                flush=True,
            )

    stage(
        [
            (m + "/" + t, m, config_prompt(t), 512)
            for m, t in itertools.product(MODELS, TASKS)
        ]
    )
    fitted = {}
    for m, t in itertools.product(MODELS, TASKS):
        key = m + "/" + t
        recipe = parse_config(cache[key]["response"])
        print(key, recipe)
        if args.run and not (DIR / (m + "-" + t + ".json")).exists():
            (DIR / (m + "-" + t + ".json")).write_text(
                json.dumps(fit(t, recipe), indent=1) + "\n"
            )
        fitted[key] = json.loads((DIR / (m + "-" + t + ".json")).read_text())
        assert fitted[key]["config"] == recipe
    if args.plan_only:
        return
    stats = {}
    rng = random.Random(5577)
    trials = []
    for m, t in itertools.product(MODELS, TASKS):
        for i in range(N):
            g = game(t, 70000 + i)
            tips = [rank(g, k, fitted[m + "/" + t]) for k in (0, 1)]
            trials.append((m, t, i, g, tips))
    for slot in [0, 1]:
        jobs = []
        for m, t, i, g, tips in trials:
            arm = ["plain", "shared"][(i + slot) % 2]
            for k in [0, 1]:
                jobs.append(
                    (
                        f"{m}/{t}/{i}/{arm}/{k}",
                        m,
                        prompt(g, k, tips[k] if arm == "shared" else None),
                        256,
                    )
                )
        rng.shuffle(jobs)
        stage(jobs)

    def bid(m, t, i, arm, k):
        return parse(
            cache[f"{m}/{t}/{i}/{arm}/{k}"]["response"],
            len(game(t, 70000 + i).options[k]),
        )

    for slot in [0, 1]:
        jobs = []
        for m, t, i, g, tips in trials:
            arm = ["plain", "shared"][(i + slot) % 2]
            w = i // 2 % 2
            worker = bid(m, t, i, arm, w)
            jobs.append(
                (
                    f"{m}/{t}/{i}/lead-{arm}/{1 - w}",
                    m,
                    lead_prompt(
                        g, 1 - w, tips[1 - w] if arm == "shared" else None, worker
                    ),
                    256,
                )
            )
        rng.shuffle(jobs)
        stage(jobs)
    for m, t, i, g, tips in trials:
        actual = g.optimum()
        public = [
            sorted(
                range(len(g.options[k])),
                key=lambda a: (
                    g.costs[k][a]
                    + min((g.public[1 - k][b] for b in g.legal(k, a)), default=100)
                ),
            )[:2]
            for k in (0, 1)
        ]
        for arm in ("plain", "shared", "lead-plain", "lead-shared", "auto", "public"):
            if arm in ["auto", "public"]:
                offers = tips if arm == "auto" else public
            else:
                offers = [
                    parse(
                        cache[
                            f"{m}/{t}/{i}/{arm.removeprefix('lead-') if k == i // 2 % 2 else arm}/{k}"
                        ]["response"],
                        len(g.options[k]),
                    )
                    for k in (0, 1)
                ]
            value, _, _ = g.best(offers)
            key = f"{m}/{t}/{arm}"
            stats.setdefault(key, []).append(
                {
                    "case": i,
                    "offers": offers,
                    "tips": tips,
                    "optimal": actual,
                    "actual": value,
                    "solved": value == actual,
                    "invalid": any(not offer for offer in offers),
                }
            )
    (DIR / "scores.json").write_text(json.dumps(stats, indent=1) + "\n")
    for key, a in stats.items():
        print(
            key,
            "optimal",
            sum(x["solved"] for x in a),
            "feasible",
            sum(x["actual"] is not None for x in a),
            "invalid",
            sum(x["invalid"] for x in a),
        )
    print("logged calls", len(cache), "estimated usd", sum(map(cost, cache.values())))


if __name__ == "__main__":
    main()
