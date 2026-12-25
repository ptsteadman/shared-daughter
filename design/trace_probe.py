"""Replay two scout prompts and retain only documented textual Bedrock outputs."""

import argparse
import json
import os
from pathlib import Path

OUTPUT = Path("runs/planning-probe")
RATES = {"qwen.qwen3-next-80b-a3b": (0.15, 1.2), "us.moonshotai.kimi-k3": (3.3, 16.5)}


def unpack(response):
    text = []
    reasoning = []
    kinds = []
    for block in response["output"]["message"]["content"]:
        kinds.extend(block)
        if "text" in block:
            text.append(block["text"])
        rc = block.get("reasoningContent", {})
        if "reasoningText" in rc:
            reasoning.append(rc["reasoningText"]["text"])
        if "redactedContent" in rc:
            kinds.append("redactedContent")
    return {
        "response": "".join(text),
        "provider_text": "".join(reasoning),
        "blocks": kinds,
        "stop": response["stopReason"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()
    original = {
        r["id"]: r
        for r in map(json.loads, Path("routes/plans.jsonl").read_text().splitlines())
    }
    if args.run:
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["AWS_REGION"],
            config=Config(retries={"total_max_attempts": 1}, read_timeout=240),
        )
    OUTPUT.mkdir(exist_ok=True)
    for model, rates in RATES.items():
        for arm in ("neutral", "suggested"):
            key = f"0-{arm}/1"
            p = original[key]["prompt"]
            path = OUTPUT / f"{model}-{arm}.json"
            if args.run and not path.exists():
                config = (
                    {"maxTokens": 4096}
                    if "kimi" in model
                    else {"maxTokens": 180, "temperature": 0.7}
                )
                r = client.converse(
                    modelId=model,
                    messages=[{"role": "user", "content": [{"text": p}]}],
                    inferenceConfig=config,
                )
                usage = [r["usage"]["inputTokens"], r["usage"]["outputTokens"]]
                row = {
                    "id": key,
                    "model": model,
                    "prompt": p,
                    "settings": config,
                    "tokens": usage,
                    "usd": sum(x * y for x, y in zip(rates, usage)) / 1e6,
                    **unpack(r),
                }
                path.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n")
            row = json.loads(path.read_text())
            assert row["prompt"] == p
            print(
                key,
                model,
                row["blocks"],
                row["stop"],
                len(row["provider_text"]),
                row["usd"],
                flush=True,
            )


if __name__ == "__main__":
    main()
