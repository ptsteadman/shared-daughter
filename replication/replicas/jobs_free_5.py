import numpy as np

def fit(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    n, m, _ = X.shape
    ids = np.arange(m)

    def phi(x):
        c = x[:, 0]; e = x[:, 1]; t = c + e
        rc = np.argsort(np.argsort(c)).astype(float) / (m - 1)
        re = np.argsort(np.argsort(e)).astype(float) / (m - 1)
        rt = np.argsort(np.argsort(t)).astype(float) / (m - 1)
        zc = (c - c.mean()) / (c.std() + 1e-9)
        ze = (e - e.mean()) / (e.std() + 1e-9)
        zt = (t - t.mean()) / (t.std() + 1e-9)
        return np.column_stack([np.ones(m), -zc, -ze, -zt, -rc, -re, -rt,
                                -(zc + ze), c == c.min(), e == e.min(), t == t.min(),
                                (t - t.min()) / (t.std() + 1e-9)])

    F = np.stack([phi(x) for x in X])
    W = np.zeros(F.shape[2])
    lr = 0.5
    for it in range(5000):
        s = F @ W
        p = np.exp(s - s.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        g = F.reshape(-1, W.size).T @ (p - Y).ravel() / n
        W -= lr * g
        if it in (1000, 2500): lr *= .5

    def choose(x):
        s = phi(np.asarray(x, float)) @ W
        o = np.lexsort((ids, -s))
        return int(o[0]), int(o[1])
    return choose
