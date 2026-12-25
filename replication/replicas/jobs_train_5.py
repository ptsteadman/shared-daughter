import numpy as np

def fit(X, Y):
    X = np.array(X, dtype=float, copy=True)
    Y = np.array(Y, dtype=float, copy=True)
    n, k, _ = X.shape
    mu = X.reshape(-1, 2).mean(0); sd = X.reshape(-1, 2).std(0) + 1e-9

    def feats(x):
        a = (x[..., 0] - mu[0]) / sd[0]; b = (x[..., 1] - mu[1]) / sd[1]
        t = a + b; d = a - b
        m = t.mean(-1, keepdims=True); v = t.std(-1, keepdims=True) + 1e-9
        z = (t - m) / v
        r = np.argsort(np.argsort(t, -1), -1) / (t.shape[-1] - 1.0)
        mn = (z == z.min(-1, keepdims=True)).astype(float)
        return np.stack([a, b, t, d, z, r, mn, z * z, np.minimum(a, b), np.maximum(a, b)], -1)

    F = feats(X); T = Y / np.maximum(Y.sum(1, keepdims=True), 1e-9)
    rng = np.random.default_rng(7); Ws = []
    for lam, it, sc in [(1e-4, 2500, 0.0), (3e-4, 2500, 0.01), (1e-3, 3500, 0.02)]:
        w = rng.normal(0, sc, F.shape[-1]); mt = np.zeros_like(w); vt = np.zeros_like(w)
        for q in range(1, it + 1):
            s = F @ w; s -= s.max(1, keepdims=True)
            p = np.exp(s); p /= p.sum(1, keepdims=True)
            g = F.reshape(-1, F.shape[-1]).T @ (p - T).ravel() / n + lam * w
            mt = .9 * mt + .1 * g; vt = .999 * vt + .001 * g * g
            w -= .03 * (mt / (1 - .9 ** q)) / (np.sqrt(vt / (1 - .999 ** q)) + 1e-8)
        Ws.append(w)

    def choose(x):
        f = feats(np.asarray(x, dtype=float))
        s = sum(f @ w for w in Ws) / len(Ws)
        i = int(np.argmax(s)); s[i] = -np.inf
        j = int(np.argmax(s))
        return (i, j) if i < j else (j, i)
    return choose
