import numpy as np

def fit(X, Y):
    a = X[:, :, 0]  # own actual cost
    b = X[:, :, 1]  # noisy estimate of partner cost
    n = Y.shape[0]
    idx = np.arange(n)

    # Pick the weight on own cost vs partner estimate that makes the
    # cheapest estimated-total split most often globally optimal.
    best_w, best_score = 0.5, -1.0
    for w in np.concatenate([np.linspace(0.0, 1.0, 101),
                             np.linspace(0.3, 0.7, 81)]):
        s = w * a + (1.0 - w) * b
        top = np.argmin(s, axis=1)
        hit = Y[idx, top].mean()
        if hit > best_score:
            best_score, best_w = hit, float(w)
    w = best_w

    def choose(x):
        x = np.asarray(x, dtype=float)
        s = w * x[:, 0] + (1.0 - w) * x[:, 1]
        # stable tie-break so both bidders break ties identically
        order = np.argsort(s, kind="stable")
        i, j = int(order[0]), int(order[1])
        if i == j:  # safety, should not happen
            j = int((i + 1) % len(s))
        return [i, j]

    return choose
