import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    n = X.shape[0]
    c0 = X[:, :, 0].mean()
    c1 = X[:, :, 1].mean()
    s0 = X[:, :, 0].std() + 1e-9
    s1 = X[:, :, 1].std() + 1e-9

    def feats(Z):
        Z = np.asarray(Z, dtype=float)
        a = (Z[:, :, 0] - c0) / s0
        b = (Z[:, :, 1] - c1) / s1
        m = Z.shape[1]
        ra = np.argsort(np.argsort(Z[:, :, 0], 1), 1) / max(m - 1, 1) - .5
        rb = np.argsort(np.argsort(Z[:, :, 1], 1), 1) / max(m - 1, 1) - .5
        return np.stack((a, b, a * b, a * a, b * b, ra, rb, ra + rb,
                         a * rb, b * ra, np.ones_like(a)), -1)

    def train(F, T, lam, seed):
        rng = np.random.default_rng(seed)
        N, d = F.shape[0], F.shape[2]
        W = rng.normal(0, .01, d)
        W[0] = -1.0 / s0
        W[1] = -1.0 / s1
        mw = np.zeros_like(W); vw = np.zeros_like(W)
        for t in range(1, 4001):
            z = F @ W
            z -= z.max(1, keepdims=True)
            p = np.exp(z); p /= p.sum(1, keepdims=True)
            g = np.einsum('nij,ni->j', F, p - T) / N
            g[:-1] += lam * W[:-1]
            mw = .9 * mw + .1 * g
            vw = .999 * vw + .001 * g * g
            W -= .03 * (mw / (1 - .9**t)) / (np.sqrt(vw / (1 - .999**t)) + 1e-8)
        return W

    F = feats(X).reshape(n * 20, -1)
    mu = F.mean(0); sd = F.std(0) + 1e-9
    F = ((F - mu) / sd).reshape(n, 20, -1)
    T = Y / np.maximum(Y.sum(1, keepdims=True), 1)
    rng = np.random.default_rng(12345)
    q = rng.permutation(n); tr, va = q[:3379], q[3379:]
    best = None
    for k, lam in enumerate((0., 1e-5, 1e-4, 1e-3, 1e-2)):
        W = train(F[tr], T[tr], lam, 100 + k)
        z = F[va] @ W
        pick = np.argpartition(-z, 1, axis=1)[:, :2]
        hit = (Y[va, pick[:, 0]] + Y[va, pick[:, 1]] > 0).mean()
        mass = np.take_along_axis(T[va], pick, 1).sum(1).mean()
        if best is None or (hit, mass, -lam) > best[0]:
            best = ((hit, mass, -lam), lam)
    W = train(F, T, best[1], 999)

    def choose(x):
        A = np.asarray(x, dtype=float).reshape(1, 20, 2)
        A = (feats(A) - mu) / sd
        z = A[0] @ W
        out = np.argsort(-z, kind='stable')[:2].astype(int)
        return int(out[0]), int(out[1])
    return choose
