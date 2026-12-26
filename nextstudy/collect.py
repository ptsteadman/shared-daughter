"""Offline by default. Never import, evaluate or otherwise execute the responses."""

import argparse
import fcntl
import json
import os
from pathlib import Path

from replication.calls import MODEL, price

from .plan import WAVES, designs, reserve, review_cases, summary

OUT = Path("runs/pending")
LIMIT = 25.0


def collect(jobs, send, folder=OUT, *, limit=None):
    if limit is None:
        limit = LIMIT
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "ledger.jsonl").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.seek(0)
        pending = {}
        done = {}
        for line in f:
            r = json.loads(line)
            key = r["job"]["key"]
            if "usage" in r:
                assert pending.pop(key) == r["job"]
                done[key] = r
            else:
                pending[key] = r["job"]
        if pending:
            raise RuntimeError("Unresolved reservation. Reconcile before continuing.")

        def record(row):
            f.write(json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())

        for job in jobs:
            key = job["key"]
            if key in done:
                if done[key]["job"] != job:
                    raise ValueError("changed prompt")
                continue
            spent = sum(q["usd"] for q in done.values())
            if spent + reserve(job) > limit:
                raise RuntimeError("Cost stop")
            record({"job": job, "reserved": reserve(job)})
            usage, answer, stop = send(job)
            row = {
                "job": job,
                "usage": usage,
                "usd": price(MODEL, *usage),
                "answer": answer,
                "stop": stop,
            }
            record(row)
            done[key] = row
            if row["usd"] > reserve(job):
                raise RuntimeError("Reservation exceeded")
        return sum(q["usd"] for q in done.values())


def client():
    import boto3
    from botocore.config import Config

    api = boto3.client(
        "bedrock-runtime",
        region_name="us-west-2",
        config=Config(retries={"total_max_attempts": 1}, read_timeout=360),
    )

    def send(j):
        body = {
            "messages": [{"role": "user", "content": j["prompt"]}],
            "max_tokens": j["cap"],
            "reasoning_effort": j["effort"],
        }
        response = json.loads(
            api.invoke_model(modelId=MODEL, body=json.dumps(body))["body"].read()
        )
        u = response["usage"]
        c = response["choices"][0]
        return (
            [u["prompt_tokens"], u["completion_tokens"]],
            c["message"].get("content") or "",
            c["finish_reason"],
        )

    return send


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--wave", type=int, choices=WAVES)
    p.add_argument("--module", choices=["core", "radio", "review"])
    p.add_argument("--run", action="store_true")
    p.add_argument("--prior-usd", type=float)
    a = p.parse_args()
    if not a.run:
        print(summary())
    else:
        if (
            not a.module
            or not a.wave
            or a.prior_usd is None
            or not 0 <= a.prior_usd <= 200 - LIMIT
        ):
            p.error(
                "Need one module, wave and verified prior spending with room for full study reserve"
            )
        jobs = (
            [j for j, _, _ in review_cases(a.wave)]
            if a.module == "review"
            else [
                j
                for j in designs(a.wave)
                if ("/radio/" in j["key"]) == (a.module == "radio")
            ]
        )
        print(collect(jobs, client()))
