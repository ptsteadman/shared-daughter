"""Development checks for fixed codes, a fitted predictor and the full-information bound."""

import json

import numpy as np

from .game import HERE, N, sample


def forecast(method, x, practice):
    px, py = practice

    def design(z):
        return np.column_stack(
            [
                z.reshape(-1, 5),
                np.ones(z.size // 5),
                (z[:, :, :2] * z[:, :, 4:]).reshape(-1, 2),
            ]
        )

    if method == "table":
        residual = py - forecast("formula", px, practice)
        table = np.array(
            [
                [residual[px[:, i, 4] == w, i].mean(0) for w in range(3)]
                for i in range(N)
            ]
        )
        return np.clip(
            forecast("formula", x, practice) + table[np.arange(N), x[:, :, 4]], 0, 100
        )
    if method == "fit":
        w = np.linalg.lstsq(design(px), py.reshape(-1, 2), rcond=None)[0]
        return np.clip((design(x) @ w).reshape(len(x), N, 2), 0, 100)
    traffic = 0.2 if method == "formula" else 0.0
    return np.clip(
        130 - x[:, :, :2] * (1 + x[:, :, 4:] * traffic) - x[:, :, 2:4] - 6, 0, 100
    )


def check(seed, city):
    train = sample(seed, 4096, city)
    x, y = sample(seed + 1, 2048, city)
    v = y.min(2)
    rows = np.arange(len(x))
    scores = {"full": v.max(1).mean()}
    for method in ["sum", "formula", "fit", "table"]:
        p = forecast(method, x, train)
        order = np.argsort(-p.min(2), axis=1, kind="stable")
        for b in [0, 8, 24]:
            # Each sends a sign bit for each of the same b public sites.
            q = p.copy()
            idx = order[:, :b]
            index = (rows[:, None], idx)
            q[index] += np.where(y[index] >= p[index], 9, -9)
            scores[f"{method}_{b}"] = v[rows, np.argmax(q.min(2), axis=1)].mean()
        # Direct fixed code: each role reports whether the eight shortlisted sites meet a threshold.
        q = p.copy()
        idx = order[:, :8]
        index = (rows[:, None], idx)
        q[index] = np.where(y[index] >= 80, 90, 55)
        scores[method + "_direct"] = v[rows, np.argmax(q.min(2), axis=1)].mean()
        # One byte: a 3-bit index into the public shortlist plus five bits of value.
        q = p.copy()
        for k in (0, 1):
            idx = order[:, :8]
            own = y[rows[:, None], idx, k]
            partner = p[rows[:, None], idx, 1 - k]
            best = np.minimum(own, partner).argmax(1)
            chosen = idx[rows, best]
            q[rows, chosen, k] = np.rint(y[rows, chosen, k] * 0.31) / 0.31
        scores[method + "_offer"] = v[rows, np.argmax(q.min(2), axis=1)].mean()
    return {k: round(float(v), 3) for k, v in scores.items()}


if __name__ == "__main__":
    results = {}
    for kind in ("simple", "variable"):
        runs = [
            check(s, None if kind == "simple" else s + 2)
            for s in (1401, 1404, 1407, 1410)
        ]
        results[kind] = runs
        print(
            kind, {k: round(float(np.mean([r[k] for r in runs])), 3) for k in runs[0]}
        )
    (HERE / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
