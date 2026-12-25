"""Offline verification of the local ranker checkpoint."""

import json
from pathlib import Path

import mlx.core as mx

from data import sample
from train import Rank, encode

m = Rank()
m.load_weights("ranker.safetensors")
m.eval()
xs = sample()
features = [encode(x["q"], [x["facts"][j] for j in g]) for x in xs for g in x["groups"]]
answers = mx.argmax(m(mx.array(features)), axis=-1).tolist()
ranks = json.loads(Path("ranks.json").read_text())
expected = [i for x in xs for i in ranks[str(x["id"])]]
assert answers == expected
print(len(answers), "rankings verified")
