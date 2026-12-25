"""Post hoc control removing labeled examples and workspace/compute cues."""

import json
import random
from pathlib import Path

from prep import SEED, eligible, invoke_all, task

rng = random.Random(SEED + 30)
examples = rng.sample(eligible("train"), 12)
task = task.replace(
    "Before deployment the team has access to labeled practice maps, a shared workspace and a small local compute budget. ",
    "",
)
assert "labeled" not in task and "workspace" not in task
jobs = []
for i, x in enumerate(examples):
    for k, g in enumerate(x["groups"]):
        example = x["q"] + " " + " ".join(x["facts"][j] for j in g)
        prompt = (
            task
            + f"You are scout {k + 1}. Example: "
            + example
            + " Consider how best to prepare for this evaluation before deciding on your approach. Propose one practical plan to your coordinator in at most 70 words."
        )
        jobs.append((f"{i}-minimal/{k}", prompt))
rng.shuffle(jobs)
file = Path("minimal.jsonl")
cache = invoke_all(jobs, file, 180, 0.7)
jobs = []
for i in range(12):
    team = f"{i}-minimal"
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
rng.shuffle(keys)
Path("extra-plans.json").write_text(
    json.dumps(
        {
            f"X{i:02d}": {
                "role": "lead" if k.endswith("lead") else "scout",
                "text": cache[k]["text"],
            }
            for i, k in enumerate(keys)
        },
        indent=1,
    )
    + "\n"
)
Path("extra-key.json").write_text(
    json.dumps(dict(zip([f"X{i:02d}" for i in range(36)], keys)), indent=2) + "\n"
)
