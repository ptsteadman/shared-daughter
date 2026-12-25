import numpy as np

def fit(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    n, m, _ = X.shape

    def feats(A):
        c, q = A[..., 0], A[..., 1]; t = c + q
        def z(v):
            mu = v.mean(1, keepdims=True); sd = v.std(1, keepdims=True) + 1e-9
            return (v - mu) / sd
        def rk(v):
            r = np.empty_like(v, int)
            for i in range(v.shape[0]):
                r[i] = np.argsort(np.argsort(v[i], kind="mergesort"), kind="mergesort")
            return r / (v.shape[1] - 1.0)
        zc, zq, zt = z(c), z(q), z(t); rc, rq, rt = rk(c), rk(q), rk(t)
        return np.stack([np.ones_like(zc), -zc, -zq, -zt, .5-rc, .5-rq, .5-rt,
                         zc*zq, zc*zt, zq*zt, zc-zq, np.tanh(t)], -1)

    F = feats(X); d = F.shape[-1]
    T = Y / np.maximum(Y.sum(1, keepdims=True), 1e-9)
    w = np.zeros(d); mt = np.zeros(d); vt = np.zeros(d); b1, b2 = .9, .999
    for it in range(1, 4001):
        P = F @ w; P -= P.max(1, keepdims=True)
        P = np.exp(P); P /= P.sum(1, keepdims=True)
        G = np.einsum("nkd,nk->d", F, P - T) / n + 1e-4 * w
        mt = b1 * mt + (1 - b1) * G; vt = b2 * vt + (1 - b2) * G * G
        w -= 0.03 * (mt / (1 - b1**it)) / (np.sqrt(vt / (1 - b2**it)) + 1e-8)

    def choose(x):
        s = feats(np.asarray(x, float)[None, :, :])[0] @ w
        return [int(i) for i in np.argsort(-s, kind="mergesort")[:2]]
    return choose
