import numpy as np

def fit(X, Y):
    X = np.asarray(X)
    Y = np.asarray(Y).astype(int)
    N = len(X)

    def phi(x):
        x = np.asarray(x)
        out = []
        valid = x[:, 0] >= 0
        ids = x[valid][:, [0, 2]].ravel()
        cnt = np.bincount(ids, minlength=int(ids.max()) + 1) if ids.size else np.zeros(1)
        c = lambda p: cnt[p] if 0 <= p < len(cnt) else 0
        for i, (a, d, b) in enumerate(x):
            v = a >= 0
            o = [1.0, float(v), float(i == 0), float(i == 1), float(i == 2)]
            for k in range(4):
                o.append(float(v and d == k))
            o += [float(a == 0), float(b == 0), float(a == 1), float(b == 1),
                  float(v and {a, b} == {0, 1}),
                  float(v and (a == 0 or b == 0)), float(v and (a == 1 or b == 1)),
                  float(v and a >= 2 and b >= 2),
                  float(v and c(a) > 1), float(v and c(b) > 1),
                  float(v and a == 2), float(v and b == 2)]
            if v and (a == 0 or b == 0):
                dd = d if b == 0 else (d + 2) % 4
                o += [float(dd == k) for k in range(4)]
            else:
                o += [0.0] * 4
            if v and (a == 1 or b == 1):
                dd = d if b == 1 else (d + 2) % 4
                o += [float(dd == k) for k in range(4)]
            else:
                o += [0.0] * 4
            out.append(o)
        return np.asarray(out, float)

    P = np.stack([phi(x) for x in X])
    M = X[:, :, 0] >= 0
    mu = P[M].mean(0)
    sd = P[M].std(0) + 1e-6
    P = (P - mu) / sd
    P[~M] = 0.0
    F = P.shape[2]
    rng = np.random.RandomState(0)
    W = rng.randn(F, 3) * 0.01
    m = np.zeros_like(W)
    v = np.zeros_like(W)
    O = np.eye(3)[Y]
    for t in range(1, 601):
        Z = np.einsum('nif,fj->nij', P, W)
        Z = Z - Z.max(axis=1)[:, None, :]
        E = np.exp(Z) * M[..., None]
        Pr = E / E.sum(axis=1)[:, None, :]
        G = np.einsum('nif,nij->fj', P, (Pr - O)) / N + 1e-4 * W
        m = 0.9 * m + 0.1 * G
        v = 0.999 * v + 0.001 * G * G
        W -= 0.1 * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)

    def choose(x):
        x = np.asarray(x)
        q = (phi(x) - mu) / sd
        z = q @ W
        z[x[:, 0] < 0] = -1e9
        return int(np.argmax(z))

    return choose
