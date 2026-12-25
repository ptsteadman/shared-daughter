import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    n = X.shape[0]
    valid = X[:, :, 0] >= 0
    M = max(2, int(X[valid][:, [0, 2]].max()))

    def encode(A):
        m = A.shape[0]
        V = A[:, :, 0] >= 0
        D = M + 1
        F = np.zeros((m, 3, 4 * D + 22), dtype=np.float64)
        for i in range(m):
            cnt0 = np.zeros(D)
            cnt1 = np.zeros(D)
            dcnt = np.zeros(4)
            for j in range(3):
                if V[i, j]:
                    a, d, b = A[i, j]
                    if a <= M:
                        cnt0[a] += 1
                    if b <= M:
                        cnt1[b] += 1
                    dcnt[d] += 1
            for j in range(3):
                p = 0
                f = F[i, j]
                a, d, b = A[i, j]
                lo, hi = (a, b) if a <= b else (b, a)
                for r in (a, b, lo, hi):
                    if 0 <= r <= M:
                        f[p + r] = 1.0
                    p += D
                f[p + d] = 1.0
                f[p + 4:p + 8] = dcnt / 3.0
                f[p + 8:p + 12] = (a == (0, 1, 2, 3))
                f[p + 12:p + 16] = (b == (0, 1, 2, 3))
                f[p + 16] = a / (M + 1.0)
                f[p + 17] = b / (M + 1.0)
                f[p + 18] = (a - b) / (M + 1.0)
                f[p + 19] = (j == 0)
                f[p + 20] = (j == 1)
                f[p + 21] = (j == 2)
        return F

    F = encode(X)
    q = F.shape[2]
    W = np.zeros(q, dtype=np.float64)
    counts = np.bincount(Y, minlength=3).astype(np.float64)
    sw = (n / (3.0 * np.maximum(counts, 1.0)))[Y]
    mw = np.zeros(q)
    vw = np.zeros(q)
    rng = np.random.default_rng(12345)
    W += rng.normal(0.0, 0.001, q)

    for t in range(1, 1401):
        Z = F @ W
        Z[~valid] = -1.0e9
        Z -= Z.max(axis=1, keepdims=True)
        P = np.exp(Z)
        P /= P.sum(axis=1, keepdims=True)
        P[np.arange(n), Y] -= 1.0
        P *= sw[:, None]
        G = (F * P[:, :, None]).mean(axis=(0, 1)) + 1e-5 * W
        mw = 0.9 * mw + 0.1 * G
        vw = 0.999 * vw + 0.001 * G * G
        W -= 0.015 * (mw / (1.0 - 0.9**t)) / (
            np.sqrt(vw / (1.0 - 0.999**t)) + 1e-8
        )

    def choose(x):
        A = np.asarray(x, dtype=np.int64).reshape(1, 3, 3)
        V = A[0, :, 0] >= 0
        S = (encode(A)[0] @ W).astype(np.float64)
        S[~V] = -1.0e9
        return int(np.argmax(S))

    return choose
