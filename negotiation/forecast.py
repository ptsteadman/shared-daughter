"""Exploratory forecasts. Hold out entire games and use paired game resampling."""

import json
import sys
from pathlib import Path

import numpy as np


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def predict(x, y, test, hidden):
    mu = x.mean(0)
    sd = np.maximum(x.std(0), 0.1)
    x, test = (x - mu) / sd, (test - mu) / sd
    # Full-batch cross entropy, L2 weight penalty. No tuning on the held-out games.
    if not hidden:
        x = np.column_stack((np.ones(len(x)), x))
        w = np.zeros(x.shape[1])
        penalty = np.diag([0] + [4] * (len(w) - 1))
        for _ in range(15):
            p = sigmoid(x @ w)
            h = x.T @ ((p * (1 - p))[:, None] * x) + penalty
            w -= np.linalg.solve(h, x.T @ (p - y) + penalty @ w)
        return sigmoid(w[0] + test @ w[1:])
    rng = np.random.default_rng(117)
    w = rng.normal(0, 0.2, (x.shape[1], hidden))
    b = np.zeros(hidden)
    v = rng.normal(0, 0.2, hidden)
    c = np.log(y.mean() / (1 - y.mean()))
    for _ in range(400):
        z = np.tanh(x @ w + b)
        err = (sigmoid(z @ v + c) - y) / len(x)
        dz = (err[:, None] * v) * (1 - z * z)
        v -= 0.5 * (z.T @ err + 4 * v / len(x))
        c -= 0.5 * err.sum()
        w -= 0.5 * (x.T @ dz + 4 * w / len(x))
        b -= 0.5 * dz.sum(0)
    return sigmoid(np.tanh(test @ w + b) @ v + c)


def evaluate(data):
    rows = data["rows"]
    ids, public, us, them, outcome = map(np.array, zip(*rows, strict=True))
    games, index = np.unique(ids, return_inverse=True)
    assert len(games) == 40
    mention = (us[:, 2] + them[:, 2]) > 0
    sizes = np.column_stack((us[:, :2], them[:, :2]))
    volume = np.column_stack((public, np.log1p(sizes)))
    features = np.column_stack((volume, us[:, 2], them[:, 2]))
    # Simple comparison: training fraction by which side mentioned support.
    bucket = us[:, 2] + 2 * them[:, 2]
    table = np.zeros(len(ids))
    for fold in range(5):
        hold = index % 5 == fold
        for b in range(4):
            mask = (~hold) & (bucket == b)
            table[hold & (bucket == b)] = (outcome[mask].sum() + 1) / (mask.sum() + 2)
    probs = {"four_rates": table}
    for name, x in [
        ("public", public),
        ("volume", volume),
        ("words", features),
        ("network", features),
    ]:
        pred = np.zeros(len(ids))
        for fold in range(5):
            hold = index % 5 == fold
            pred[hold] = predict(
                x[~hold], outcome[~hold], x[hold], 8 if name == "network" else 0
            )
        probs[name] = pred
    loss = {k: (outcome - p) ** 2 for k, p in probs.items()}
    draws = np.random.default_rng(902).integers(0, len(games), (10000, len(games)))

    def contrast(a, b):
        sums = np.bincount(index, weights=loss[a] - loss[b])
        counts = np.bincount(index)
        boot = sums[draws].sum(1) / counts[draws].sum(1)
        return {
            "reduction": float(sums.sum() / len(index)),
            "central_95": np.quantile(boot, [0.025, 0.975]).tolist(),
            "games_better": int((sums > 0).sum()),
        }

    return {
        "games": len(games),
        "eligible": len(ids),
        "orders": int(sum(outcome)),
        "with_cue": [int(outcome[mention].sum()), int(mention.sum())],
        "without_cue": [int(outcome[~mention].sum()), int((~mention).sum())],
        "no_cue_but_chat": [
            int(outcome[(~mention) & (sizes.sum(1) > 0)].sum()),
            int(((~mention) & (sizes.sum(1) > 0)).sum()),
        ],
        "adjudication": data["stats"],
        "brier": {k: float(v.mean()) for k, v in loss.items()},
        "public_to_words": contrast("public", "words"),
        "volume_to_words": contrast("volume", "words"),
        "rates_to_neural": contrast("four_rates", "network"),
        "words_to_neural": contrast("words", "network"),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(json.loads(Path(sys.argv[1]).read_text())), indent=2))
