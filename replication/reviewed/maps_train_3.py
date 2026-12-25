import numpy as np

def fit(X, Y):
    X = np.asarray(X)
    Y = np.asarray(Y, dtype=np.int64)
    n = X.shape[0]

    def feats(v):
        F = np.zeros((3, 88))
        valid = v[:, 0] >= 0
        cnt0 = cnt1 = 0
        for e in v[valid]:
            cnt0 += (e[0] == 0) or (e[2] == 0)
            cnt1 += (e[0] == 1) or (e[2] == 1)
        for j in range(3):
            f = np.zeros(88)
            f[0] = 1.0
            f[1 + j] = 1.0
            if not valid[j]:
                F[j] = f
                continue
            a, d, b = map(int, v[j])
            f[4 + min(a, 7)] = 1.0
            f[12 + d] = 1.0
            f[16 + min(b, 7)] = 1.0
            z0 = (a == 0) or (b == 0)
            z1 = (a == 1) or (b == 1)
            f[24] = z0
            f[25] = z1
            f[26] = a in (0, 1)
            f[27] = b in (0, 1)
            f[28] = cnt0
            f[29] = cnt1
            f[30] = cnt0 * z0
            f[31] = cnt1 * z1
            # Direction interacted with whether either endpoint is special.
            f[32 + 4 * z0 + d] = 1.0
            f[40 + 4 * z1 + d] = 1.0
            # Endpoint identities relative to fixed rooms.
            f[48 + min(a, 7)] = z0
            f[56 + min(a, 7)] = z1
            f[64 + min(b, 7)] = z0
            f[72 + min(b, 7)] = z1
            f[80] = (a + b) / 7.0
            f[81] = abs(a - b) / 7.0
            f[82] = a / 7.0
            f[83] = b / 7.0
            f[84 + min(cnt0, 2)] = 1.0
            F[j] = f
        return F

    A = np.empty((n, 3, 88))
    for i in range(n):
        A[i] = feats(X[i])

    rng = np.random.default_rng(12345)
    W = rng.normal(0.0, 0.01, 88)
    m = np.zeros(88)
    v = np.zeros(88)
    rate = 0.025

    for t in range(1, 601):
        S = A @ W
        S -= S.max(axis=1, keepdims=True)
        P = np.exp(S)
        P /= P.sum(axis=1, keepdims=True)
        P[np.arange(n), Y] -= 1.0
        G = (A.transpose(0, 2, 1) @ P[:, :, None]).mean(axis=(0, 2))
        G += 1e-4 * W
        m = 0.9 * m + 0.1 * G
        v = 0.999 * v + 0.001 * G * G
        W -= rate * (m / (1.0 - 0.9**t)) / (np.sqrt(v / (1.0 - 0.999**t)) + 1e-8)

    def choose(x):
        return int(np.argmax(feats(np.asarray(x)) @ W))

    return choose
