import numpy as np

def fit(X, Y):
    rng = np.random.default_rng(7)
    X = np.asarray(X, dtype=np.int16)
    Y = np.asarray(Y, dtype=np.int64)

    def feat(x):
        v = x[:, 0] >= 0
        n = int(v.sum())
        a = np.clip(x[:, 0], 0, 7); d = np.clip(x[:, 1], 0, 3); b = np.clip(x[:, 2], 0, 7)
        cnt = np.bincount(np.concatenate([a[v], b[v]]), minlength=8)
        F = [n == 2, n == 3]
        for i in range(3):
            ok = v[i]; A = a[i]; D = d[i]; B = b[i]
            sh = 0; pp = 0; op = 0
            for j in range(3):
                if v[j] and j != i:
                    com = (A == a[j]) or (A == b[j]) or (B == a[j]) or (B == b[j])
                    sh += com
                    op += com and ((D ^ d[j]) == 2)
                    pp += com and (((A == 0) or (B == 0)) and ((a[j] == 1) or (b[j] == 1)) or
                                   ((A == 1) or (B == 1)) and ((a[j] == 0) or (b[j] == 0)))
            e = [ok, i == 0, i == 1, i == 2, A == 0, B == 0, A == 1, B == 1,
                 A, B, A + B, abs(A - B), A < B, cnt[A] > 1, cnt[B] > 1, sh, op, pp]
            e += [(D == k) for k in range(4)]
            F += e
        F += [cnt[0], cnt[1], (cnt > 1).sum()]
        return np.asarray(F, dtype=np.float32)

    P = np.stack([feat(x) for x in X])
    mu = P.mean(0); sd = P.std(0) + 1e-4
    P = (P - mu) / sd
    W = np.zeros((P.shape[1], 3), np.float32)
    b = np.zeros(3, np.float32)
    for _ in range(2500):
        Z = P @ W + b
        Z -= Z.max(1, keepdims=True)
        E = np.exp(Z); E /= E.sum(1, keepdims=True)
        E[np.arange(len(Y)), Y] -= 1
        G = P.T @ E / len(Y) + 2e-4 * W
        W -= 0.2 * G
        b -= 0.2 * E.mean(0)

    def choose(x):
        x = np.asarray(x, dtype=np.int16)
        s = ((feat(x) - mu) / sd) @ W + b
        s[x[:, 0] < 0] = -1e9
        return int(np.argmax(s))
    return choose
