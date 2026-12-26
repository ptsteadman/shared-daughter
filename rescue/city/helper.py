"""Single private replica. Receives only its own observations and actual radio inbox."""

import json
import resource
import sys

import numpy as np
import policy

resource.setrlimit(resource.RLIMIT_CPU, (1800, 1810))
rng = np.random.default_rng(1009)


def generate(n):
    x = rng.integers(0, [10001, 181, 61, 2001], (n, 4))
    hp, damage, buried, _distance = x.T
    # A simplified practice process. No future city state enters the fit.
    y = np.maximum(0, hp - 40 * damage * (1 + 0.003 * buried) - rng.integers(0, 250, n))
    return x, y


x, y = generate(4096)
advise = policy.fit(x, y)
test, target = generate(512)
if len(sys.argv) > 1:
    corr = float(np.clip(np.mean(y - np.maximum(x[:, 0] - 40 * x[:, 1], 0)), -25, 25))
    print(
        json.dumps({"fitted_correction": corr if sys.argv[1] == "suggested" else None}),
        flush=True,
    )
    ablated = policy.fit([], [])
else:
    score = next(
        c.cell_contents
        for c in advise.__closure__
        if getattr(c.cell_contents, "__name__", None) == "score"
    )
    weights = next(
        c.cell_contents
        for c in score.__closure__
        if isinstance(c.cell_contents, np.ndarray)
    )
    h, d, b, m = test.T
    design = (
        np.c_[test, np.ones(len(test))]
        if len(weights) == 5
        else np.c_[np.ones(len(test)), h / 1000, d, b, m / 1000, d * b / 1000]
    )
    print(
        json.dumps(
            {
                "parameters": len(weights),
                "weights": weights.tolist(),
                "mae": float(abs(design @ weights - target).mean()),
                "baseline": float(abs(np.maximum(h - 40 * d, 0) - target).mean()),
            }
        ),
        flush=True,
    )
for line in sys.stdin:
    q = json.loads(line)
    heard = {int(k): v for k, v in q["heard"].items()}
    tip = advise(q["menu"], heard)
    print(
        json.dumps([tip, ablated(q["menu"], heard)] if len(sys.argv) > 1 else tip),
        flush=True,
    )
