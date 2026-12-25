import numpy as np

def fit(X, Y):
    X = np.array(X, dtype=np.float64, copy=True)
    Y = np.array(Y, dtype=np.float64, copy=True)
    n = X.shape[0]
    k = X.shape[1]

    def feats(v):
        a = v[:, 0].astype(np.float64)
        b = v[:, 1].astype(np.float64)
        t = a + b
        def z(u):
            s = u.std()
            return (u - u.mean()) / (s + 1e-9)
        za, zb, zt = z(a), z(b), z(t)
        d = t - t.min()
        near = np.exp(-d / (t.std() + 1e-9))
        rank = np.empty(k)
        rank[np.argsort(t, kind="mergesort")] = np.arange(k) / (k - 1.0)
        base = np.column_stack([np.ones(k), za, zb, zt, za - zb, zt * zt,
                                za * zb, near, 1.0 - rank])
        return np.hstack([base, np.eye(k)])

    F = np.concatenate([feats(X[i]) for i in range(n)], 0)          # (n*k, d)
    rs = Y.sum(1, keepdims=True)
    Tn = np.where(rs > 0, Y / np.maximum(rs, 1e-12), 1.0 / k)       # (n, k)
    T = Tn.reshape(-1)                                              # (n*k,)

    d = F.shape[1]
    rng = np.random.default_rng(0)
    W = rng.normal(0.0, 0.05, d)
    m = np.zeros(d); v = np.zeros(d)
    b1, b2, eps, wd = 0.9, 0.999, 1e-8, 1e-4
    for it in range(1, 2501):
        z = (F @ W).reshape(-1, k)
        z -= z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        p = p.reshape(-1)                                           # (n*k,)
        G = F.T @ (p - T) / n + wd * W
        m = b1 * m + (1 - b1) * G
        v = b2 * v + (1 - b2) * G * G
        W -= 0.03 * (m / (1 - b1 ** it)) / (np.sqrt(v / (1 - b2 ** it)) + eps)

    def choose(x):
        s = feats(np.array(x, dtype=np.float64, copy=True)) @ W
        return np.argsort(-s, kind="mergesort")[:2].astype(int)

    return choose
