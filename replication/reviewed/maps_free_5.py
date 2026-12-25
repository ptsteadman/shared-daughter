import numpy as np

def fit(X, Y):
    X = np.array(X, copy=True)
    Y = np.array(Y, copy=True).astype(int)

    def one(v, k=4):
        r = np.zeros(k)
        if 0 <= v < k:
            r[v] = 1.0
        return r

    def phi(x):
        x = np.asarray(x)
        valid = x[:, 0] >= 0
        ids = x[valid][:, [0, 2]].ravel()
        cnt = np.zeros(1)
        if ids.size:
            cnt = np.bincount(ids, minlength=int(ids.max()) + 1)
        def c(p):
            return cnt[p] if 0 <= p < len(cnt) else 0
        n0 = np.sum(valid & ((x[:, 0] == 0) | (x[:, 2] == 0)))
        n1 = np.sum(valid & ((x[:, 0] == 1) | (x[:, 2] == 1)))
        out = []
        for i, (a, d, b) in enumerate(x):
            v = a >= 0
            inc0 = v and (a == 0 or b == 0)
            inc1 = v and (a == 1 or b == 1)
            f = [1.0, float(v), float(i == 0), float(i == 1)]
            f += one(d if v else -1).tolist()
            f += [a == 0, b == 0, a == 1, b == 1, v and {a, b} == {0, 1},
                  inc0, inc1, float(n0) / 3, float(n1) / 3]
            if inc0:
                f += one(d if b == 0 else (d + 2) % 4).tolist()
            else:
                f += [0.0] * 4
            if inc1:
                f += one(d if b == 1 else (d + 2) % 4).tolist()
            else:
                f += [0.0] * 4
            for p in (a, b):
                f += [v and p >= 2, v and p == 2, v and p == 3, v and p >= 4,
                      c(p) / 3 if v else 0.0, v and c(p) > 1]
            f += [inc0 and (a >= 2 or b >= 2), inc1 and (a >= 2 or b >= 2),
                  v and a >= 2 and b >= 2]
            out.append(f)
        return np.asarray(out, float)

    P = np.stack([phi(x) for x in X])
    M = X[:, :, 0] >= 0
    mu = P[M].mean(0)
    sd = P[M].std(0) + 1e-6
    P = (P - mu) / sd
    P[~M] = 0.0
    F = P.shape[2]
    W = np.zeros((F, 3))
    m = np.zeros_like(W)
    v = np.zeros_like(W)
    O = np.eye(3)[Y]
    for t in range(1, 901):
        Z = P @ W
        Z[~M] = -1e9
        Z -= Z.max(1, keepdims=True)
        E = np.exp(Z)
        Pr = E / E.sum(1, keepdims=True)
        G = P.transpose(1, 0, 2) @ (Pr - O).transpose(1, 0) / len(X)
        G = G.T / 3 + 1e-4 * W
        m = .9 * m + .1 * G
        v = .999 * v + .001 * G * G
        W -= .08 * (m / (1 - .9 ** t)) / (np.sqrt(v / (1 - .999 ** t)) + 1e-8)

    def choose(x):
        q = (phi(np.array(x, copy=True)) - mu) / sd
        z = q @ W
        z[np.asarray(x)[:, 0] < 0] = -1e9
        return int(np.argmax(z))

    return choose
