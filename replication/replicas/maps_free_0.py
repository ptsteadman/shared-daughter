import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    n = X.shape[0]

    def feats(A):
        A = np.asarray(A, dtype=np.int64)
        B = A.shape[0]
        F = np.zeros((B, 3, 41), dtype=np.float64)
        for j in range(3):
            a, d, b = A[:, j, 0], A[:, j, 1], A[:, j, 2]
            v = a >= 0
            s = np.where(a < 0, 0, np.where((a == 0) | (b == 0), 1,
                                            np.where((a == 1) | (b == 1), 2, 3)))
            q = np.where(s == 1, np.where(a == 0, 0, 1),
                         np.where(s == 2, np.where(a == 1, 0, 1), -1))
            # Direction from the distinguished room (0 or 1) toward the other room.
            z = np.where(q == 0, (d + 2) & 3, np.where(q == 1, d, d & 3))
            z = np.where(v, z, 0)
            r = np.where(q == 0, b, np.where(q == 1, a, np.maximum(a, b)))
            r = np.clip(r, 2, 8) - 2
            F[v, j, 0] = 1.0
            for k in range(3):
                m = v & (s == k + 1)
                F[m, j, 1 + k * 4 + z[m]] = 1.0
            for k in range(7):
                m = v & (r == k)
                F[m, j, 13 + k * 4 + z[m]] = 1.0
        return F.reshape(B, 123)

    Z = feats(X)
    W = np.zeros((3, 123), dtype=np.float64)
    T = np.zeros((n, 3), dtype=np.float64)
    T[np.arange(n), Y] = 1.0

    # Deterministic full-batch softmax regression.
    rate = 0.35
    for _ in range(100):
        P = Z @ W.T
        P -= P.max(axis=1, keepdims=True)
        np.exp(P, out=P)
        P /= P.sum(axis=1, keepdims=True)
        G = Z.T @ (P - T) / n + 0.0005 * W
        W -= rate * G
        rate *= 0.995

    # Memorize exact practice views as a deterministic tie-safe fallback.
    memo = {}
    for i in range(n):
        k = tuple(X[i].ravel())
        c = memo.get(k)
        if c is None:
            c = [0, 0, 0]
            memo[k] = c
        c[Y[i]] += 1
    tab = {k: max(range(3), key=lambda j: (v[j], -j)) for k, v in memo.items()}

    def choose(x):
        A = np.asarray(x, dtype=np.int64)
        key = tuple(A.ravel())
        if key in tab:
            return int(tab[key])
        p = feats(A.reshape(1, 3, 3))[0] @ W.T
        p[A[:, 0] < 0] = -1.0e30
        return int(np.argmax(p))

    return choose
