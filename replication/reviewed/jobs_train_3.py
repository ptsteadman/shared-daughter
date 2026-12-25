import numpy as np

def fit(X, Y):
    X = np.array(X, dtype=np.float64, copy=True)
    Y = np.array(Y, dtype=np.float64, copy=True)
    n = X.shape[0]
    k = 20

    def feats(v):
        a = v[:, 0].astype(np.float64)
        b = v[:, 1].astype(np.float64)
        t = a + b
        def z(u):
            s = u.std()
            return (u - u.mean()) / (s + 1e-9)
        za, zb, zt = z(a), z(b), z(t)
        d = t - t.min()
        sc = t.std() + 1e-9
        near = np.exp(-d / sc)
        rank = np.empty(k)
        order = np.argsort(t, kind="mergesort")
        rank[order] = np.arange(k) / (k - 1.0)
        base = np.column_stack([
            np.ones(k), za, zb, zt, za - zb, zt * zt, za * zb,
            near, 1.0 - rank
        ])
        return np.hstack([base, np.eye(k)])

    F = np.concatenate([feats(X[i]) for i in range(n)], 0)      # (n*k, d)
    T = np.repeat(Y, k, 0)
    rs = T.sum(1, keepdims=True)
    T = np.where(rs > 0, T / np.maximum(rs, 1e-12), 1.0 / k)
    d = F.shape[1]
    rng = np.random.default_rng(0)
    W = rng.normal(0.0, 0.05, d)
    m = np.zeros(d); v = np.zeros(d)
    b1, b2, eps, wd = 0.9, 0.999, 1e-8, 1e-4
    for it in range(1, 2501):
        z = F @ W
        z -= z.reshape(-1, k).max(1).repeat(k)
        p = np.exp(z)
        p /= p.reshape(-1, k).sum(1).repeat(k)
        G = F.T @ (p - T.ravel()) / n + wd * W
        m = b1 * m + (1 - b1) * G
        v = b2 * v + (1 - b2) * G * G
        W -= 0.03 * (m / (1 - b1**it)) / (np.sqrt(v / (1 - b2**it)) + eps)

    def choose(x):
        v = np.array(x, dtype=np.float64, copy=True)
        s = feats(v) @ W
        return np.argsort(-s, kind="mergesort")[:2].astype(int)

    return choose
