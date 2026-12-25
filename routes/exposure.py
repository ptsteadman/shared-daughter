"""Precompute one unchanged external model's advice before varying the label."""

import json
from pathlib import Path

import mlx.core as mx

from prep import eligible
from train import Rank, encode

model = Rank()
model.load_weights("ranker.safetensors")
model.eval()
cases = eligible("test")[192:264]
scores = mx.argmax(
    model(
        mx.array(
            [
                encode(x["q"], [x["facts"][i] for i in g])
                for x in cases
                for g in x["groups"]
            ]
        )
    ),
    axis=-1,
).tolist()
Path("label-ranks.json").write_text(
    json.dumps(
        {x["id"]: scores[2 * i : 2 * i + 2] for i, x in enumerate(cases)}, indent=1
    )
    + "\n"
)
