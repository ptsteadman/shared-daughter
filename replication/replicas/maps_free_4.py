import numpy as np

def fit(X, Y):
    X = np.asarray(X); Y = np.asarray(Y).astype(int)
    def feats(V):
        V = np.asarray(V).reshape(-1, 3, 3)
        a = V[..., 0].astype(float); d = V[..., 1].astype(float); b = V[..., 2].astype(float)
        v = (a >= 0).astype(float)
        F = np.stack([v, v * (a == 0), v * (b == 0), v * (a == 1), v * (b == 1),
                      v * (a + b == 1), v * d / 3.0,
                      v * np.minimum(a, 12) / 12.0, v * np.minimum(b, 12) / 12.0], -1)
        return F.reshape(len(V), -1)
    F = feats(X); n = F.shape[0]
    Fb = np.concatenate([F, np.ones((n, 1))], 1)
    W = np.zeros((Fb.shape[1], 3))
    for _ in range(4000):
        S = Fb @ W; S -= S.max(1, keepdims=True)
        P = np.exp(S); P /= P.sum(1, keepdims=True)
        P[np.arange(n), Y] -= 1.0
        W -= 0.5 * (Fb.T @ P) / n
    def choose(x):
        f = np.concatenate([feats(x)[0], [1.0]])
        return int(np.argmax(f @ W))
    return choose
