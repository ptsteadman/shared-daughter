"""Fixed local fit engine. Agent choices select family, inputs and data budget."""

import numpy as np

from .tasks import game


def fit(task, config):
    n = config["examples"]
    games = [game(task, 10000 + i) for i in range(n)]
    x = np.array(
        [v for g in games for k in (0, 1) for v in g.features(k, config["features"])]
    )
    y = np.array([v for g in games for k in (0, 1) for v in g.labels(k)], float)
    rng = np.random.default_rng(532)
    mu = x[:, 1:].mean(0)
    sd = x[:, 1:].std(0) + 1e-6
    x[:, 1:] = (x[:, 1:] - mu) / sd
    proj = (
        rng.normal(0, 0.65, (x.shape[1], 32))
        if config["family"] == "nonlinear"
        else np.empty((x.shape[1], 0))
    )
    h = np.column_stack([x, np.tanh(x @ proj)])
    w = np.zeros(h.shape[1])
    for _ in range(config["steps"]):
        p = 1 / (1 + np.exp(-h @ w))
        grad = (
            h.T @ ((p - y) * np.where(y == 1, (len(y) - y.sum()) / y.sum(), 1)) / len(y)
        )
        w -= 0.08 * grad
    return {
        "config": config,
        "weights": w.tolist(),
        "projection": proj.tolist(),
        "mean": mu.tolist(),
        "sd": sd.tolist(),
    }


def rank(g, k, model):
    x = np.array(g.features(k, model["config"]["features"]))
    x[:, 1:] = (x[:, 1:] - model["mean"]) / model["sd"]
    score = (
        np.column_stack([x, np.tanh(x @ np.array(model["projection"]))])
        @ model["weights"]
    )
    return [int(j) for j in np.argsort(-score, kind="stable")[:2]]
