import numpy as np

def fit(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    N, M, _ = X.shape
    C = X[:, :, 0]
    # subspace of all exact 3-of-6 subset-sum vectors
    _, _, Vt = np.linalg.svd(C - C.mean(0), full_matrices=False)
    B = np.concatenate([np.ones((M, 1)), Vt[:5].T], 1)  # span(1, subset sums)
    P = B @ np.linalg.pinv(B)

    def feats(x):
        c = x[..., 0]; e = x[..., 1]
        ep = (e @ P.T) if x.ndim == 3 else (P @ e)
        t = c + ep
        def z(v):
            m = v.mean(-1, keepdims=True); s = v.std(-1, keepdims=True) + 1e-9
            return (v - m) / s
        def r(v):
            o = np.argsort(v, -1); q = np.empty_like(o)
            np.put_along_axis(q, o, np.arange(v.shape[-1]), -1)
            return q / (v.shape[-1] - 1.0)
        zc, ze, zt = z(c), z(ep), z(t)
        return np.stack([zc, ze, zt, r(c), r(ep), r(t), zc - ze, zc * ze], -1)

    F = feats(X).reshape(-1, 8)
    mu = F.mean(0); sd = F.std(0) + 1e-9
    F = ((F - mu) / sd).reshape(N, M, 8)
    w = np.zeros(8); b = 0.0; mw = np.zeros(8); vw = np.zeros(8); mb = vb = 0.0
    lr = 0.05
    for it in range(2500):
        S = F @ w + b
        S -= S.max(1, keepdims=True)
        E = np.exp(S); p = E / E.sum(1, keepdims=True)
        g = (p - Y / (Y.sum(1, keepdims=True) + 1e-9)) / N
        gw = np.einsum('nmk,nm->k', F, g) + 1e-4 * w
        gb = g.sum()
        mw = .9 * mw + .1 * gw; vw = .999 * vw + .001 * gw * gw
        mb = .9 * mb + .1 * gb; vb = .999 * vb + .001 * gb * gb
        w -= lr * mw / (np.sqrt(vw) + 1e-8); b -= lr * mb / (np.sqrt(vb) + 1e-8)

    def choose(x):
        f = (feats(np.asarray(x, float)) - mu) / sd
        s = f @ w + b
        return tuple(np.argsort(s)[-2:][::-1].astype(int))
    return choose
