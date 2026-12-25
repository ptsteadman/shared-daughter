import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    n_items = X.shape[1]
    rng = np.random.default_rng(12345)

    def features(A):
        A = np.asarray(A, dtype=float)
        one = A.ndim == 2
        if one:
            A = A[None, :, :]
        o = A[..., 0]
        p = A[..., 1]
        s = o + p
        base = np.stack((o, p, s), -1)
        fs = [o, p, s, o * p, np.abs(o - p),
          np.minimum(o, p), np.maximum(o, p)]
        for m in (o, p, s):
            order = np.argsort(m, axis=1, kind="stable")
            rank = np.empty_like(order)
            np.put_along_axis(rank, order,
                              np.arange(m.shape[1])[None, :], 1)
            r = rank / max(1, m.shape[1] - 1)
            gap = m - m.min(axis=1, keepdims=True)
            spread = np.percentile(m, 75, axis=1, keepdims=True) - \
                     np.percentile(m, 25, axis=1, keepdims=True) + 1e-9
            fs.extend((gap, gap * gap, r,
                       np.exp(-3.0 * r), np.exp(-9.0 * r),
                       np.exp(-gap / spread)))
        rs = np.argsort(np.argsort(s, axis=1, kind="stable"),
                        axis=1, kind="stable")
        for k in (1, 2, 3, 4):
            fs.append((rs < k).astype(float))
        F = np.stack(fs, axis=-1)
        return F[0] if one else F

    F = features(X)
    mu = F.mean(axis=(0, 1), keepdims=True)
    sd = F.std(axis=(0, 1), keepdims=True) + 1e-8
    F = (F - mu) / sd

    t = Y.copy()
    z = t.sum(axis=1, keepdims=True)
    t[z[:, 0] <= 0] = 1.0 / n_items
    t = t / t.sum(axis=1, keepdims=True)

    w = np.zeros(F.shape[2])
    m = np.zeros_like(w)
    v = np.zeros_like(w)
    lr, b1, b2, eps = 0.03, 0.9, 0.999, 1e-8

    for it in range(1, 1201):
        q = F @ w
        q -= q.max(axis=1, keepdims=True)
        np.exp(q, out=q)
        q /= q.sum(axis=1, keepdims=True)
        g = np.tensordot(F, q - t, axes=((0, 1), (0, 1))) / F.shape[0]
        g += 2e-5 * w
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        w -= lr * (m / (1 - b1 ** it)) / (np.sqrt(v / (1 - b2 ** it)) + eps)

    def choose(x):
        f = (features(np.asarray(x, dtype=float)) - mu[0]) / sd[0]
        score = f @ w
        return np.argsort(-score, kind="stable")[:2].astype(int)

    return choose
