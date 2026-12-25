import numpy as np

def fit(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    n = len(X)
    rng = np.random.default_rng(12345)

    def feats(V):
        V = V.reshape(-1, 20, 2)
        a = V[..., 0]; b = V[..., 1]; z = a + b
        s = z.std(1, keepdims=True) + 1e-6
        g = np.clip((z - z.min(1, keepdims=True)) / s, 0, 30)
        o = np.argsort(np.argsort(z, 1), 1)
        oa = np.argsort(np.argsort(a, 1), 1)
        ob = np.argsort(np.argsort(b, 1), 1)
        sa = a.std(1, keepdims=True) + 1e-6
        sb = b.std(1, keepdims=True) + 1e-6
        return np.stack((
            (z - z.mean(1, keepdims=True)) / s,
            g, np.minimum(g * g, 25.),
            np.exp(-g / .15), np.exp(-g / .4), np.exp(-g),
            np.exp(-g / 2.5), np.exp(-g / 6),
            o / 19., oa / 19., ob / 19.,
            (a - a.mean(1, keepdims=True)) / sa,
            (b - b.mean(1, keepdims=True)) / sb,
            ((a - b) - (a - b).mean(1, keepdims=True)) / (sa + sb)
        ), -1)

    F = feats(X); d = F.shape[2]
    F2 = F.reshape(n, -1)
    p = rng.permutation(n); tr = p[:int(.8 * n)]
    w = np.zeros(d); m = np.zeros(d); v = np.zeros(d)

    for t in range(1, 2501):
        q = F[tr] @ w
        q -= q.max(1, keepdims=True)
        q = np.exp(q); q /= q.sum(1, keepdims=True)
        q -= Y[tr]
        g = F2[tr].T @ q.ravel() / len(tr) + .002 * w
        m = .9 * m + .1 * g; v = .999 * v + .001 * g * g
        w -= .025 * (m / (1 - .9 ** t)) / (np.sqrt(v / (1 - .999 ** t)) + 1e-8)

    def score_model(u):
        return feats(np.asarray(u, float)) @ w

    # Recover mutual role-pairs via noisy cross-estimates.
    lab = Y.argmax(1)
    mate = -np.ones(n, dtype=int)
    for k in np.unique(lab):
        ix = np.flatnonzero(lab == k)
        D = ((X[ix, None, :, 0] - X[None, ix, :, 1]) ** 2).sum(2)
        mate[ix] = ix[D.argmin(1)]
    pairs = [(i, mate[i]) for i in range(n)
             if i < mate[i] and mate[mate[i]] == i]

    def objective(scorefun, ids):
        good = 0
        for i, j in ids:
            A = np.argsort(scorefun(X[i])[0])[:2]
            B = np.argsort(scorefun(X[j])[0])[:2]
            C = np.intersect1d(A, B)
            if len(C):
                tt = X[i, C, 0] + X[j, C, 0]
                good += C[tt.argmin()] == Y[i].argmax()
        return good / max(len(ids), 1)

    zp = rng.permutation(len(pairs))
    check = [pairs[i] for i in zp[:min(700, len(pairs))]]
    use_model = objective(score_model, check) >= objective(
        lambda u: (u[..., 0] + u[..., 1]).reshape(1, 20), check)

    if use_model:
        def choose(x):
            s = score_model(np.asarray(x, float))[0]
            return np.argsort(s)[:2].astype(int)
    else:
        def choose(x):
            z = np.asarray(x, float).sum(1)
            return np.argsort(z)[:2].astype(int)
    return choose
