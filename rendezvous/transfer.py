"""Compare a local error table with transferring it unchanged to another synthetic city."""

import json

import numpy as np

from .check import forecast
from .game import sample


def points(x, y, p, bits):
    rows = np.arange(len(x))
    q = p.copy()
    order = np.argsort(-p.min(2), axis=1, kind="stable")[:, :bits]
    idx = (rows[:, None], order)
    q[idx] += np.where(y[idx] >= p[idx], 9, -9)
    return float(y.min(2)[rows, q.min(2).argmax(1)].mean())


def trial(i):
    target, origin, train, test = range(850000 + i * 4, 850004 + i * 4)
    x, y = sample(test, 1024, target)
    local = sample(train, 4096, target)
    foreign = sample(train, 4096, origin)
    policies = {
        "fixed": forecast("formula", x, local),
        "local": forecast("table", x, local),
        "transferred": forecast("table", x, foreign),
    }
    return [[points(x, y, p, b) for b in (0, 8)] for p in policies.values()]


if __name__ == "__main__":
    scores = np.array([trial(i) for i in range(24)])
    print(
        json.dumps(
            {
                "cities": len(scores),
                "means_silent_radio": dict(
                    zip(
                        ("fixed", "local", "transferred"),
                        scores.mean(0).tolist(),
                        strict=True,
                    )
                ),
                "cities_local_beats_fixed_radio": int(
                    (scores[:, 1, 1] > scores[:, 0, 1]).sum()
                ),
                "cities_transfer_beats_fixed_radio": int(
                    (scores[:, 2, 1] > scores[:, 0, 1]).sum()
                ),
            },
            indent=2,
        )
    )
