"""Resumable independent calls with conservative pre-batch reservation."""

import json
import logging
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPEAT = os.getenv("K3_REPEAT") == "1"
ROOT = Path("runs/repeat" if REPEAT else "runs/k3")
MODEL = "us.moonshotai.kimi-k3"
QWEN = "qwen.qwen3-next-80b-a3b"
LOG = logging.getLogger(__name__)
LIMIT = 21.0 if REPEAT else 14.0


def read(path):
    return (
        [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    )


def request(key, prompt, cap=64, effort="none", system="", model=MODEL):
    return {
        "key": key,
        "prompt": prompt,
        "cap": cap,
        "effort": effort,
        "system": system,
        "model": model,
    }


def price(m, a, b):
    x, y = (3.30, 16.50) if m == MODEL else (0.15, 1.2)
    return (x * a + y * b) / 1e6


def spend():
    return sum(r["usd"] for p in ROOT.glob("*.jsonl") for r in read(p))


class Log:
    def __init__(self, name, live):
        self.path = ROOT / (name + ".jsonl")
        rows = read(self.path)
        self.cache = {r["key"]: r for r in rows}
        assert len(self.cache) == len(rows)
        self.live = live
        if live:
            import boto3
            from botocore.config import Config

            self.client = boto3.client(
                "bedrock-runtime",
                region_name=os.environ["AWS_REGION"],
                config=Config(
                    retries={"total_max_attempts": 1},
                    read_timeout=360,
                    max_pool_connections=18,
                ),
            )

    def send(self, j):
        messages = (
            [{"role": "system", "content": j["system"]}] if j["system"] else []
        ) + [{"role": "user", "content": j["prompt"]}]
        for i in range(9):
            try:
                if j["model"] == MODEL:
                    body = {
                        "messages": messages,
                        "max_tokens": j["cap"],
                        "reasoning_effort": j["effort"],
                    }
                    r = json.loads(
                        self.client.invoke_model(modelId=MODEL, body=json.dumps(body))[
                            "body"
                        ].read()
                    )
                    u = r["usage"]
                    a, b = u["prompt_tokens"], u["completion_tokens"]
                    choice = r["choices"][0]
                    msg = choice["message"]
                    stop = choice["finish_reason"]
                    reasoning = u.get("completion_tokens_details", {}).get(
                        "reasoning_tokens"
                    )
                    text = msg.get("content") or ""
                    trace = msg.get("reasoning_content") or ""
                else:
                    r = self.client.converse(
                        modelId=QWEN,
                        messages=[{"role": "user", "content": [{"text": j["prompt"]}]}],
                        inferenceConfig={"maxTokens": j["cap"], "temperature": 0.0},
                    )
                    a, b = r["usage"]["inputTokens"], r["usage"]["outputTokens"]
                    text = "".join(
                        q.get("text", "") for q in r["output"]["message"]["content"]
                    )
                    trace, reasoning, stop = "", None, r["stopReason"]
                return dict(
                    **j,
                    response=text,
                    provider_text=trace,
                    reasoning_tokens=reasoning,
                    stop=stop,
                    tokens=[a, b],
                    usd=price(j["model"], a, b),
                )
            except self.client.exceptions.ThrottlingException:
                time.sleep(min(30, 2**i) + random.random())
            except (
                self.client.exceptions.ServiceUnavailableException,
                self.client.exceptions.InternalServerException,
            ):
                time.sleep(min(15, 2**i))
        raise RuntimeError("Retry limit reached")

    def stage(self, jobs, workers=10):
        jobs = list(jobs)
        assert len({j["key"] for j in jobs}) == len(jobs)
        todo = []
        for j in jobs:
            if j["key"] in self.cache:
                assert j.items() <= self.cache[j["key"]].items(), j["key"]
            else:
                todo.append(j)
        if not todo:
            return
        if not self.live:
            raise RuntimeError(f"{len(todo)} missing requests in {self.path}")
        for i in range(0, len(todo), workers * 4):
            group = todo[i : i + workers * 4]
            if (
                spend()
                + sum(
                    price(j["model"], len(j["prompt"].encode()) + 500, j["cap"])
                    for j in group
                )
                > LIMIT
            ):
                raise RuntimeError("Cost guard")
            with (
                ThreadPoolExecutor(max_workers=workers) as pool,
                self.path.open("a") as file,
            ):
                errors = []
                for future in as_completed([pool.submit(self.send, j) for j in group]):
                    if future.exception() is not None:
                        errors.append(future.exception())
                        continue
                    r = future.result()
                    self.cache[r["key"]] = r
                    file.write(json.dumps(r, ensure_ascii=False) + "\n")
                    file.flush()
                LOG.info(
                    "%s %s records, estimated cumulative USD %.4f",
                    self.path,
                    len(self.cache),
                    spend(),
                )
                if errors:
                    raise errors[0]

    def text(self, key):
        return self.cache[key]["response"]
