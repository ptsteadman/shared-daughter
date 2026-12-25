import numpy as np

def fit(X, Y):
    X = np.asarray(X); Y = np.asarray(Y).astype(int)

    def feats(E):
        E = np.asarray(E)
        a = E[..., 0]; d = E[..., 1]; b = E[..., 2]
        pad = a < 0
        a2 = np.where(pad, 9, a).astype(float)
        b2 = np.where(pad, 9, b).astype(float)
        mn = np.minimum(a2, b2); mx = np.maximum(a2, b2)
        cols = [np.ones_like(a2),
                (a == 0).astype(float), (b == 0).astype(float),
                (a == 1).astype(float), (b == 1).astype(float),
                ((a2 <= 1) & (b2 <= 1)).astype(float),
                ((a2 <= 2) & (b2 <= 2)).astype(float),
                ((a2 == 2) | (b2 == 2)).astype(float),
                mn / 9.0, mx / 9.0, (a2 + b2) / 18.0, (a2 - b2) / 9.0,
                pad.astype(float)]
        for k in range(4):
            cols.append((d == k).astype(float))
        return np.stack(cols, -1)

    F = feats(X)
    w = np.zeros(F.shape[2])
    idx = np.arange(len(Y))
    for _ in range(40):
        s = F @ w
        s[F[..., -1] > 0.5] = -1e9
        p = s.argmax(1)
        bad = idx[p != Y]
        if len(bad) == 0:
            break
        for i in bad:
            w += F[i, Y[i]] - F[i, p[i]]

    def choose(x):
        f = feats(np.asarray(x)[None])[0]
        s = f @ w
        s[f[:, -1] > 0.5] = -1e18
        return int(s.argmax())

    return choose
