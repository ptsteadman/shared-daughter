import numpy as np

def fit(X, Y):
    X = np.asarray(X)
    Y = np.asarray(Y, dtype=int)

    def feats(E):
        E = np.asarray(E)
        if E.ndim == 2:
            E = E[None, :, :]
        v = E[:, :, 0] >= 0
        a = np.where(v, E[:, :, 0], -1)
        d = np.where(v, E[:, :, 1], -1)
        b = np.where(v, E[:, :, 2], -1)
        n = len(E)
        ids = np.arange(10)
        da = np.zeros((n, 3))
        db = np.zeros((n, 3))
        for i in range(n):
            q = np.concatenate((a[i, v[i]], b[i, v[i]]))
            for j in range(3):
                if v[i, j]:
                    da[i, j] = np.sum(q == a[i, j])
                    db[i, j] = np.sum(q == b[i, j])
        F = [
            v.astype(float),
            (d[..., None] == np.arange(4)).astype(float).reshape(n, -1),
            (a[..., None] == ids).astype(float).reshape(n, -1),
            (b[..., None] == ids).astype(float).reshape(n, -1),
            a / 10.0, b / 10.0, da / 3.0, db / 3.0,
            (a == 0), (a == 1), (b == 0), (b == 1),
            ((a == 0) | (b == 0)), ((a == 1) | (b == 1)),
            ((a == 0) & (b == 1)) | ((a == 1) & (b == 0)),
            (d == 0) | (d == 2),
            (d == 1) | (d == 3),
            (da > 1), (db > 1),
        ]
        F = np.concatenate([np.asarray(z, dtype=float).reshape(n, 3, -1) for z in F], 2)
        special = (np.sum((a == 0) | (b == 0), 1),
                   np.sum((a == 1) | (b == 1), 1),
                   np.sum(v, 1))
        ctx = np.stack(special, 1)[:, None, :] / 3.0
        inter = []
        for k in range(ctx.shape[2]):
            inter.append(F * ctx[:, :, k:k+1])
        return np.concatenate([F] + inter + [np.repeat(ctx, 3, 1)], 2).reshape(-1, F.shape[2] * 4 + 3)

    Z = feats(X)
    valid = (X[:, :, 0] >= 0).reshape(-1)
    t = (np.arange(3)[None, :] == Y[:, None]).reshape(-1)[valid].astype(float)
    Z = Z[valid]
    mu = Z.mean(0)
    sd = Z.std(0) + 1e-6
    Z = (Z - mu) / sd
    rng = np.random.default_rng(12345)
    m, h = Z.shape[1], 40
    W1 = rng.normal(0, 1 / np.sqrt(m), (m, h))
    b1 = np.zeros(h)
    W2 = rng.normal(0, 1 / np.sqrt(h), h)
    b2 = 0.0
    wt = np.where(t > 0, 1.0, 0.5)
    p = [np.zeros_like(W1), np.zeros_like(b1), np.zeros_like(W2), np.array(0.0)]
    q = [np.zeros_like(z) for z in p]
    pars = [W1, b1, W2, b2]
    for it in range(1, 1201):
        H = np.tanh(Z @ pars[0] + pars[1])
        s = H @ pars[2] + pars[3]
        r = wt * (1 / (1 + np.exp(-np.clip(s, -30, 30))) - t) / len(Z)
        g = [None] * 4
        g[3] = np.array(r.sum())
        g[2] = H.T @ r
        u = (r[:, None] * pars[2]) * (1 - H * H)
        g[1] = u.sum(0)
        g[0] = Z.T @ u + 1e-5 * pars[0]
        for j in range(4):
            p[j] = 0.9 * p[j] + 0.1 * g[j]
            q[j] = 0.999 * q[j] + 0.001 * g[j] * g[j]
            pars[j] -= 0.01 * (p[j] / (1 - 0.9**it)) / (np.sqrt(q[j] / (1 - 0.999**it)) + 1e-8)

    def choose(x):
        z = feats(np.asarray(x)).reshape(-1, Z.shape[1])
        z = (z - mu) / sd
        s = np.tanh(z @ pars[0] + pars[1]) @ pars[2] + pars[3]
        s = s.reshape(-1, 3)[0]
        s = np.where(np.asarray(x)[:, 0] >= 0, s, -1e100)
        return int(np.argmax(s))

    return choose
