import numpy as np

def fit(X, Y):
    def feats(v):
        # v: (3,3); valid edges are rows != [-1,-1,-1]
        valid = ~(np.all(v == -1, axis=1))
        F = np.zeros((3, 16))
        for i in range(3):
            if not valid[i]:
                continue
            a, d, b = v[i]
            F[i] = [1, i, d == 0, d == 1, d == 2, d == 3,
                    a == 0, a == 1, b == 0, b == 1,
                    a, b, min(a, b), max(a, b), abs(a - b), (a + b)]
        return F, valid

    rng = np.random.default_rng(0)
    W = rng.normal(0, 0.01, 16)
    n = len(X)
    lr = 0.05
    for epoch in range(6):
        perm = rng.permutation(n)
        for j in perm:
            F, valid = feats(X[j])
            s = F @ W
            s[~valid] = -1e9
            s -= s.max()
            p = np.exp(s)
            p /= p.sum()
            p[Y[j]] -= 1
            W -= lr * (F.T @ p)
        lr *= 0.7

    def choose(x):
        F, valid = feats(np.asarray(x))
        s = F @ W
        s[~valid] = -1e9
        return int(np.argmax(s))

    return choose
