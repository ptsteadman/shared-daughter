"""Compute wave-level outcomes without selecting the best authors."""

import json
import sys

import numpy as np

from .collect import OUT
from .plan import DESIGN_INSTRUCTIONS, DRAWS, WAVES
from .worlds import channel, dataset, offers


def controls(task, wave):
    x, y, games = dataset(task, wave)
    if task == "radio":
        train, labels, _ = dataset(task, wave, True)

        def group(z):
            return (z[:, :, 0] * 9 + z[:, :, 1] * 3 + z[:, :, 2]).astype(int)

        ids = group(train).ravel()
        table = (np.bincount(ids, weights=labels.ravel(), minlength=18) + 1) / (
            np.bincount(ids, minlength=18) + 2
        )
        return {
            k: channel(x, y, [p, p])
            for k, p in {
                "persistence": x[:, :, 0],
                "frequency": table[group(x)],
            }.items()
        }
    return {
        name: offers(
            games,
            [
                np.argsort(cost[k::2], axis=1, kind="stable")[:, :2].tolist()
                for k in [0, 1]
            ],
        )
        for name, cost in {"own": x[:, :, 0], "sum": x.sum(axis=2)}.items()
    }


def rate(task, r):
    m = r.get("true", {}).get("metrics")
    if m is None:
        return 0.0
    return m["bits4"] if task == "radio" else m["wins"] / m["games"]


def summarize(task, by_wave):
    rng = np.random.default_rng(20261226)
    means = {}
    for arm in DESIGN_INSTRUCTIONS:
        means[arm] = np.array(
            [
                [rate(task, by_wave[w][f"{w}/{task}/{arm}/{i}"]) for i in range(DRAWS)]
                for w in WAVES
            ]
        )

    def sampled(a):
        return np.mean(
            [rng.choice(row, size=(10000, DRAWS)).mean(axis=1) for row in a], axis=0
        )

    out = {}
    for arm, a in means.items():
        out[arm] = {"waves": a.mean(axis=1).tolist(), "mean": float(a.mean())}
        if arm != "fixed":
            ref = means["fixed"]
            out[arm].update(
                delta=float(a.mean() - ref.mean()),
                interval=np.quantile(
                    sampled(a) - sampled(ref), [0.025, 0.975]
                ).tolist(),
            )
    return out


if __name__ == "__main__":
    task = sys.argv[1]
    if task not in ("jobs", "paths", "radio"):
        raise ValueError(task)
    module = "radio" if task == "radio" else "core"
    data = {w: json.loads((OUT / f"{module}-{w}.json").read_text()) for w in WAVES}
    print(
        json.dumps(
            {
                "authors": summarize(task, data),
                "controls": [controls(task, w) for w in WAVES],
            },
            indent=2,
        )
    )
