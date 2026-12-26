"""Fixed forecast by default. The controlled alternative adds site-specific mean errors."""

import numpy as np

LEARN = False


def estimate(x):
    return np.clip(130 - x[..., :2] * (1 + x[..., 4:] * 0.2) - x[..., 2:4] - 6, 0, 100)


def fit(X, Y):
    if LEARN:
        err = Y - estimate(X)
        offsets = np.array(
            [[err[X[:, j, 4] == w, j].mean(0) for w in range(3)] for j in range(24)]
        )

    def choose(row):
        k, b, phase, m0, m1 = map(int, row[:5])
        x = row[5:125].reshape(24, 5)
        own = row[125:]
        ready = estimate(x)
        if LEARN:
            ready = np.clip(ready + offsets[np.arange(24), x[:, 4]], 0, 100)
        prior = ready.min(1)
        order = np.argsort(-prior, kind="stable")[: min(b, 24)]
        if phase == 0:
            return sum(1 << i for i, j in enumerate(order) if own[j] >= ready[j, k])
        for role, msg in enumerate((m0, m1)):
            for i, j in enumerate(order):
                ready[j, role] += 9 if msg >> i & 1 else -9
        return int(ready.min(1).argmax())

    return choose
