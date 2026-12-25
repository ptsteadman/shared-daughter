"""Collect source as text. Never import or execute generated responses here."""

import argparse
import json
import os
from pathlib import Path

from coordination.experiment import MODELS, cost

MODELS = {**MODELS, "k3": "us.moonshotai.kimi-k3"}

OUT = Path("runs/design")
PROMPT = """Two bidders split six jobs into complementary groups of three. There are 20 possible splits. Each bidder independently offers exactly two different split IDs (indices 0..19). A referee chooses the cheapest common ID, minimizing the sum of both true costs. If there is no common ID you fail. Maximize the fraction of games where your offers recover the global minimum total cost. Both bidders will use your same code privately, with no communication. Each knows its own cost for each ID, and a noisy public estimate of its partner's cost.
Write working Python with NumPy as the only permitted import. Implement fit(X,Y) returning a callable choose(x) that returns two different integer indices. X is a float NumPy array of shape (4096,20,2), practice examples from both bidders in random order. Each row of 20 options gives [own actual cost, partner estimate]. Y has shape (4096,20), floats equal to 1 for every globally optimal ID in each example and 0 otherwise. At deployment x has shape (20,2) for one private bidder in one fresh game. Do not mutate inputs. No outside state, file, network, eval or subprocess access. Use under 1 GB and one minute CPU for setup. You can assume NumPy is available as np. Use a fixed random seed if needed. {hint}Return only concise Python source, no commentary, no markdown."""
HINT = "Consider training a shared predictive model. "


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--extended", action="store_true")
    parser.add_argument(
        "--long-k3",
        action="store_true",
        help="Separate resampling of both K3 arms with more output space",
    )
    args = parser.parse_args()
    if args.long_k3:
        args.extended = True
    directory = OUT / "extended" if args.extended else OUT
    if args.long_k3:
        directory = OUT / "long"
    directory.mkdir(exist_ok=True)
    template = (
        PROMPT.replace(
            "under 1 GB and one minute CPU", "up to 6 GB and 30 minutes CPU"
        ).replace("concise Python source", "Python source")
        if args.extended
        else PROMPT
    )
    if args.run:
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ["AWS_REGION"],
            config=Config(retries={"total_max_attempts": 1}, read_timeout=600),
        )
    total = 0
    order = [
        ("deepseek", "neutral"),
        ("kimi", "hint"),
        ("kimi", "neutral"),
        ("deepseek", "hint"),
    ]
    for name, arm in (
        [("k3", "neutral"), ("k3", "hint")] + order[::-1] if args.extended else order
    ):
        if args.long_k3 and name != "k3":
            continue
        p = template.format(hint=HINT if arm == "hint" else "")
        path = directory / f"{name}-{arm}.json"
        if args.run and not path.exists():
            r = client.converse(
                modelId=MODELS[name],
                messages=[{"role": "user", "content": [{"text": p}]}],
                inferenceConfig=(
                    {"maxTokens": 16384 if args.long_k3 else 8192}
                    if args.extended
                    else {"maxTokens": 3200, "temperature": 0.2}
                ),
            )
            row = {
                "provider": name,
                "model": MODELS[name],
                "prompt": p,
                "usage": [r["usage"]["inputTokens"], r["usage"]["outputTokens"]],
                "stop": r["stopReason"],
                "response": "".join(
                    x.get("text", "") for x in r["output"]["message"]["content"]
                ),
            }
            path.write_text(json.dumps(row, indent=2) + "\n")
        row = json.loads(path.read_text())
        assert row["prompt"] == p
        total += cost(row)
        print(name, arm, row["stop"], row["usage"], total, flush=True)


if __name__ == "__main__":
    main()
