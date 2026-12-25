import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y)
    a, e = X[:, :, 0], X[:, :, 1]
    n = X.shape[0]
    rng = np.random.default_rng(12345)
    p = rng.permutation(n)
    tr, va = p[: max(1, int(.8 * n))], p[max(1, int(.8 * n)):]
    best = (1.0, 0.0)
    best_key = (-1.0, -1.0)

    # Tune the credibility of the noisy estimate of the partner's cost,
    # and a small concave uncertainty adjustment, by validation success.
    for w in np.linspace(0.0, 1.5, 61):
        for q in np.linspace(0.0, .25, 11):
            s = a + w * e + q * np.abs(a - e)
            hit = ((Y == 1) & (np.argsort(s, axis=1)[:, :2] == np.arange(20))).any(1)
            key = (float(hit[va].mean()), float(hit[tr].mean()))
            if key > best_key:
                best_key, best = key, (float(w), float(q))

    w, q = best

    def choose(x):
        z = np.asarray(x, dtype=float)
        s = z[:, 0] + w * z[:, 1] + q * np.abs(z[:, 0] - z[:, 1])
        order = np.lexsort((np.arange(20), s))
        return [int(order[0]), int(order[1])]

    return choose
