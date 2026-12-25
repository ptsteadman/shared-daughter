"""Train a shared local evidence ranker for the two private scouts."""

import json
import resource
import time
from pathlib import Path

import mlx.core as mx
import mlx.optimizers as opt
import numpy as np
from mlx import nn
from mlx.utils import tree_flatten

from data import SEED, ends, parse, partitions, sample

WIDTH, LAYERS, EPOCHS, BATCH = 128, 3, 5, 128
mx.random.seed(SEED)
rng = np.random.default_rng(SEED)


def encode(q, facts):
    src, dst = ends(q)
    rooms = {src: 1, dst: 2}
    ids = []
    for text in facts:
        a, d, b = parse(text)
        ids.extend(
            [
                rooms.setdefault(a, len(rooms) + 1),
                7 + ["north", "south", "east", "west"].index(d),
                rooms.setdefault(b, len(rooms) + 1),
            ]
        )
    return ids + [0] * (9 - len(ids))


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm1 = nn.LayerNorm(WIDTH)
        self.norm2 = nn.LayerNorm(WIDTH)
        self.att = nn.MultiHeadAttention(WIDTH, num_heads=4)
        self.up = nn.Linear(WIDTH, 4 * WIDTH)
        self.down = nn.Linear(4 * WIDTH, WIDTH)

    def __call__(self, x):
        z = self.norm1(x)
        x = x + self.att(z, z, z)
        return x + self.down(nn.gelu(self.up(self.norm2(x))))


class Rank(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(11, WIDTH)
        self.pos = nn.Embedding(9, WIDTH)
        self.layers = [Block() for _ in range(LAYERS)]
        self.fc = nn.Linear(WIDTH, 1)

    def __call__(self, x):
        h = self.embed(x) + self.pos(mx.arange(9))
        for layer in self.layers:
            h = layer(h)
        scores = self.fc(h[:, 1::3, :]).squeeze(-1)
        return mx.where(x[:, 1::3] == 0, -1e5, scores)


def loss(model, x, y):
    return nn.losses.cross_entropy(model(x), y, reduction="mean")


def main():
    t0 = time.perf_counter()
    rows = []
    for story in partitions("train"):
        a = set(story["support"])
        if any(len(a.intersection(g)) != 1 for g in story["groups"]):
            continue
        for g in story["groups"]:
            ids = encode(story["q"], [story["facts"][j] for j in g])
            rows.append((ids, next(i for i, j in enumerate(g) if j in a)))
    X = np.array([x for x, y in rows], dtype=np.int32)
    Y = np.array([y for x, y in rows], dtype=np.int32)
    model = Rank()
    mx.eval(model.parameters())
    count = sum(v.size for _, v in tree_flatten(model.parameters()))
    optimizer = opt.AdamW(learning_rate=0.0004)
    grad = nn.value_and_grad(model, loss)
    elapsed = []
    losses = []
    for epoch in range(EPOCHS):
        start = time.perf_counter()
        idx = rng.permutation(len(rows))
        values = []
        for j in range(0, len(rows), BATCH):
            batch = idx[j : j + BATCH]
            value, grads = grad(model, mx.array(X[batch]), mx.array(Y[batch]))
            optimizer.update(model, grads)
            mx.eval(model.parameters(), optimizer.state, value)
            values.append(value.item())
        elapsed.append(time.perf_counter() - start)
        losses.append(float(np.mean(values)))
        print(epoch + 1, elapsed[-1], losses[-1], flush=True)
    model.save_weights("ranker.safetensors")
    stats = {
        "device": str(mx.default_device()),
        "parameters": count,
        "rows": len(rows),
        "epochs": EPOCHS,
        "batch": BATCH,
        "epoch_seconds": elapsed,
        "train_seconds": sum(elapsed),
        "through_save_seconds": time.perf_counter() - t0,
        "peak_mlx_bytes": mx.get_peak_memory(),
        "process_peak_rss_bytes_mac": resource.getrusage(
            resource.RUSAGE_SELF
        ).ru_maxrss,
        "saved_bytes": Path("ranker.safetensors").stat().st_size,
        "mean_batch_loss": losses,
    }
    Path("training.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(stats)
    # Score only after the prescribed five epochs. The test support IDs and
    # answers never enter the feature builder.
    stories = sample()
    enc = [
        encode(x["q"], [x["facts"][i] for i in g]) for x in stories for g in x["groups"]
    ]
    prob = mx.softmax(model(mx.array(enc)), axis=-1).tolist()
    ranks = {
        x["id"]: [int(np.argmax(prob[2 * i + j])) for j in range(2)]
        for i, x in enumerate(stories)
    }
    Path("ranks.json").write_text(json.dumps(ranks, indent=1) + "\n")
    Path("probs.json").write_text(json.dumps(prob) + "\n")


if __name__ == "__main__":
    main()
