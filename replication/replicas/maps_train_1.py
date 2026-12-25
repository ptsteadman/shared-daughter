import numpy as np

def fit(X, Y):
    X = np.asarray(X); Y = np.asarray(Y).astype(int)
    n = X.shape[0]

    def feat(V):
        V = np.asarray(V).reshape(-1, 3, 3)
        m = V.shape[0]
        a = V[..., 0].astype(float); d = V[..., 1]; b = V[..., 2].astype(float)
        val = (V[..., 0] >= 0).astype(float)
        F = np.zeros((m, 3, 16))
        F[..., 0] = val
        for k in range(4):
            F[..., 1 + k] = val * (d == k)
        F[..., 5] = val * (a == 0); F[..., 6] = val * (a == 1)
        F[..., 7] = val * (b == 0); F[..., 8] = val * (b == 1)
        F[..., 9] = val * (a == b)
        F[..., 10] = val * (a > 1) * (b > 1)
        # shared-room indicators (connectivity within the view)
        for i in range(3):
            ca = np.zeros(m); cb = np.zeros(m)
            for j in range(3):
                if j != i:
                    ca += (a[:, i] == a[:, j]) + (a[:, i] == b[:, j])
                    cb += (b[:, i] == a[:, j]) + (b[:, i] == b[:, j])
            F[:, i, 11] = val[:, i] * (ca > 0)
            F[:, i, 12] = val[:, i] * (cb > 0)
            F[:, i, 13] = val[:, i] * np.minimum(ca + cb, 3)
        F[..., 14] = val * ((a == 0) | (b == 0)) * ((a == 1) | (b == 1))
        F[..., 15] = val
        return F.reshape(m, 48)

    F = feat(X)
    rng = np.random.default_rng(0)
    W = rng.normal(0, 0.01, (48, 3)); bb = np.zeros(3)
    lr = 0.5
    for _ in range(4000):
        Z = F @ W + bb
        Z -= Z.max(1, keepdims=True)
        P = np.exp(Z); P /= P.sum(1, keepdims=True)
        P[np.arange(n), Y] -= 1
        P /= n
        W -= lr * (F.T @ P); bb -= lr * P.sum(0)

    def choose(x):
        z = feat(x) @ W + bb
        return int(np.argmax(z[0]))
    return choose
