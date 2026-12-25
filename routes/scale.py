"""A separate local training-cost check using a causal byte language model."""

import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.optimizers as optim
import numpy as np
from mlx import nn
from mlx.utils import tree_flatten

from data import SEED, load
from train import WIDTH, Block


class LM(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(256, WIDTH)
        self.pos = nn.Embedding(128, WIDTH)
        self.layers = [Block() for _ in range(3)]
        self.fc = nn.Linear(WIDTH, 256)

    def __call__(self, x):
        h = self.embed(x) + self.pos(mx.arange(x.shape[1]))
        mask = nn.MultiHeadAttention.create_additive_causal_mask(x.shape[1])
        for layer in self.layers:
            z = layer.norm1(h)
            h = h + layer.att(z, z, z, mask=mask)
            h = h + layer.down(nn.gelu(layer.up(layer.norm2(h))))
        return self.fc(h)


def loss(m, tokens):
    return nn.losses.cross_entropy(m(tokens[:, :-1]), tokens[:, 1:], reduction="mean")


def fit(seed):
    mx.random.seed(seed)
    rng = np.random.default_rng(SEED)
    data = "\n".join(" ".join(x["facts"] + [x["q"]]) for x in load("train")).encode()
    a = np.frombuffer(data, dtype="uint8")
    model = LM()
    mx.eval(model.parameters())
    optimizer = optim.AdamW(learning_rate=0.0005)
    grad = nn.value_and_grad(model, loss)
    losses = []
    start = time.perf_counter()
    for i in range(400):
        ix = rng.integers(0, len(a) - 129, size=(8, 1)) + np.arange(129)
        value, grads = grad(model, mx.array(a[ix].astype("int32")))
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, value)
        losses.append(value.item())
    elapsed = time.perf_counter() - start
    return model, elapsed, losses


if __name__ == "__main__":
    model, elapsed, losses = fit(SEED)
    stats = {
        "parameters": sum(v.size for _, v in tree_flatten(model.parameters())),
        "seconds": elapsed,
        "peak_mlx_bytes": mx.get_peak_memory(),
        "steps": 400,
        "batch": 8,
        "context": 128,
        "tokens": 400 * 8 * 128,
        "train_loss_first20": np.mean(losses[:20]),
        "train_loss_last20": np.mean(losses[-20:]),
    }
    print(stats)
    Path("scale.json").write_text(json.dumps(stats, indent=2) + "\n")
