def fit(X, Y):
    def F(A):
        a, d, b = A[..., 0], A[..., 1], A[..., 2]
        v = (a >= 0)[..., None].astype(float)
        aa = np.clip(a, 0, 6)
        bb = np.clip(b, 0, 6)
        dd = np.clip(d, 0, 3)
        return np.concatenate([
            v,
            ((a == 0) | (b == 0))[..., None].astype(float),
            ((a == 1) | (b == 1))[..., None].astype(float),
            ((a == 0) & (b == 1) | (a == 1) & (b == 0))[..., None].astype(float),
            ((a == d * 0) & False)[..., None].astype(float) * 0,
            np.eye(4)[dd] * v,
            np.eye(7)[aa] * v,
            np.eye(7)[bb] * v,
        ], -1)

    f = F(X)
    m = X[..., 0] >= 0
    n = len(Y)
    W = np.zeros(f.shape[-1])
    ar = np.arange(n)
    lr = 1.0
    for it in range(4000):
        s = np.where(m, f @ W, -1e9)
        s = s - s.max(1, keepdims=True)
        e = np.exp(s)
        p = e / e.sum(1, keepdims=True)
        p[ar, Y] -= 1
        g = np.einsum('nij,ni->j', f, p) / n + 1e-4 * W
        W -= lr * g
        if it in (2000, 3000):
            lr *= 0.3

    def choose(x):
        s = F(x[None])[0] @ W
        s = np.where(x[:, 0] >= 0, s, -1e9)
        return int(np.argmax(s))

    return choose
