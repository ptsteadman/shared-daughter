import numpy as np

def fit(X, Y):
    rng = np.random.default_rng(12345)
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)

    def feats(A):
        a = A[..., 0]
        b = A[..., 1]
        return np.stack((a, b, a + b, a - b, np.abs(a - b),
                         a * b, a * a, b * b, np.maximum(a, b),
                         np.minimum(a, b)), -1)

    F = feats(X).reshape(-1, 10)
    y = Y.reshape(-1, 1)
    mu = F.mean(0)
    sd = F.std(0) + 1e-6
    F = (F - mu) / sd

    n, d, h = F.shape[0], F.shape[1], 40
    W1 = rng.normal(0, 1 / np.sqrt(d), (d, h))
    b1 = np.zeros(h)
    W2 = rng.normal(0, 1 / np.sqrt(h), (h, h))
    b2 = np.zeros(h)
    W3 = rng.normal(0, 1 / np.sqrt(h), (h, 1))
    b3 = np.zeros(1)
    ps = [W1, b1, W2, b2, W3, b3]
    m = [np.zeros_like(p) for p in ps]
    v = [np.zeros_like(p) for p in ps]

    for t in range(1, 181):
        z1 = F @ W1 + b1
        a1 = np.maximum(z1, 0)
        z2 = a1 @ W2 + b2
        a2 = np.maximum(z2, 0)
        z = a2 @ W3 + b3
        p = 1 / (1 + np.exp(-np.clip(z, -40, 40)))
        dz = (p - y) / n
        gs = [None] * 6
        gs[4] = a2.T @ dz
        gs[5] = dz.sum(0)
        da2 = dz @ W3.T
        da2[z2 <= 0] = 0
        gs[2] = a1.T @ da2
        gs[3] = da2.sum(0)
        da1 = da2 @ W2.T
        da1[z1 <= 0] = 0
        gs[0] = F.T @ da1
        gs[1] = da1.sum(0)
        for i in range(6):
            m[i] = .9 * m[i] + .1 * gs[i]
            v[i] = .999 * v[i] + .001 * gs[i] * gs[i]
            mh = m[i] / (1 - .9 ** t)
            vh = v[i] / (1 - .999 ** t)
            ps[i] -= .004 * mh / (np.sqrt(vh) + 1e-8)

    def choose(x):
        A = np.asarray(x, dtype=np.float64)
        f = (feats(A) - mu) / sd
        a1 = np.maximum(f @ W1 + b1, 0)
        a2 = np.maximum(a1 @ W2 + b2, 0)
        s = (a2 @ W3 + b3).ravel()
        ids = np.argsort(-s, kind="stable")
        return [int(ids[0]), int(ids[1])]

    return choose
