import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=float).copy()
    Y = np.asarray(Y, dtype=float).copy()
    n, m, _ = X.shape

    # Scale costs within each view, making the rule insensitive to units.
    mu = X.mean(axis=1, keepdims=True)
    sd = X.std(axis=1, keepdims=True) + 1e-8
    Z = (X - mu) / sd
    a, b = Z[..., 0], Z[..., 1]
    F = np.stack([
        a, b, a + b, a - b, np.abs(a - b), np.minimum(a, b),
        np.maximum(a, b), a * b, a * a, b * b, np.ones_like(a)
    ], axis=2)

    # Rank every optimal split above every nonoptimal split by logistic loss.
    P, N = [], []
    for i in range(n):
        p = np.flatnonzero(Y[i] > 0.5)
        q = np.flatnonzero(Y[i] <= 0.5)
        if len(p) and len(q):
            for j in p:
                P.append(F[i, j])
                N.append(F[i, q])
    P = np.asarray(P)
    N = np.asarray(N)
    D = N - P
    D -= D.mean(0)
    D /= D.std(0) + 1e-8

    rng = np.random.default_rng(12345)
    w = np.zeros(D.shape[1])
    v = np.zeros_like(w)
    t = min(900, max(250, len(D) // 80))
    bs = min(8192, len(D))
    for k in range(t):
        idx = rng.choice(len(D), bs, replace=len(D) < bs)
        d = D[idx]
        g = -(d * (-d @ w / (1 + np.exp(np.abs(d @ w)))).reshape(-1, 1)).mean(0)
        # Stable equivalent of the gradient; replace with the direct expression.
        s = d @ w
        sig = 1.0 / (1.0 + np.exp(-np.clip(s, -40, 40)))
        g = (d * (sig - 1.0)[:, None]).mean(0) + 1e-5 * w
        v = 0.9 * v + g
        w -= 0.08 * v / (1 - 0.9 ** (k + 1))

    dm = D.mean(0)
    dsd = D.std(0) + 1e-8
    w = w / dsd

    def choose(x):
        x = np.asarray(x, dtype=float)
        z = (x - x.mean(axis=0)) / (x.std(axis=0) + 1e-8)
        a, b = z[:, 0], z[:, 1]
        f = np.stack([
            a, b, a + b, a - b, np.abs(a - b), np.minimum(a, b),
            np.maximum(a, b), a * b, a * a, b * b, np.ones(20)
        ], axis=1)
        score = (f - dm) @ w
        r = np.lexsort((np.arange(20), score))
        return np.array([r[0], r[1]], dtype=int)

    return choose
