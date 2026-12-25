import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    rng = np.random.default_rng(12345)

    def features(A):
        # Candidate-local geometry plus order-independent context.
        A = np.asarray(A, dtype=np.int64)
        single = A.ndim == 2
        if single:
            A = A[None, :, :]
        n = A.shape[0]
        e = A.reshape(n, 3, 3)
        v = (e[:, :, 0] >= 0).astype(np.float64)
        a, d, b = e[:, :, 0], e[:, :, 1], e[:, :, 2]

        def onehot(z, k, lo=0):
            q = np.clip(z - lo, 0, k - 1)
            out = np.zeros(z.shape + (k,), dtype=np.float64)
            np.put_along_axis(out, q[..., None], 1.0, 2)
            return out * v[..., None]

        ea = (a == 0).astype(np.float64) * v
        eb = (a == 1).astype(np.float64) * v
        ec = (b == 0).astype(np.float64) * v
        ed = (b == 1).astype(np.float64) * v
        ep = np.stack((ea, eb, ec, ed), 2)
        oh_d = onehot(d, 4)
        cross = (ep[:, :, :, None] * oh_d[:, :, None, :]).reshape(n, 3, 16)

        local = np.concatenate((
            v[:, :, None], oh_d, onehot(a, 7), onehot(b, 7),
            ep, cross
        ), 2)

        both = np.concatenate((e[:, :, :1], e[:, :, 2:]), 2)
        g_ep = np.stack([
            ((both == j).sum((1, 2)) / 6.0) for j in range(4)
        ], 1)
        g_d = np.stack([
            ((d == j) * v).sum(1)[:, None] / 3.0 for j in range(4)
        ], 1).reshape(n, 4)
        glob = np.concatenate((v.sum(1, keepdims=True) / 3.0, g_ep, g_d), 1)
        inter = (ep.reshape(n, 3, 4, 1) * g_ep.reshape(n, 1, 1, 4)).reshape(n, 3, 16)

        occ = []
        for j in range(7):
            c = ((both == j).sum(2) / 6.0).astype(np.float64)
            occ += [(a == j) * c[:, None], (b == j) * c[:, None]]
        occ = np.stack(occ, 2).reshape(n, 3, 14)
        F = np.concatenate((local, glob[:, None, :].repeat(3, 1), inter, occ), 2)
        return F[0] if single else F

    Phi = features(X)                         # (n, 3, f)
    n, _, f = Phi.shape
    W = rng.normal(0.0, 0.01, (3, f))
    mw = np.zeros_like(W); vw = np.zeros_like(W)
    b1, b2, lam = 0.9, 0.999, 2e-5

    for t in range(1, 2501):
        S = np.einsum('nef,ef->ne', Phi, W)
        S -= S.max(1, keepdims=True)
        P = np.exp(S); P /= P.sum(1, keepdims=True)
        P[np.arange(n), Y] -= 1.0
        G = np.einsum('ne,nef->ef', P, Phi) / n + lam * W
        mw = b1 * mw + (1 - b1) * G
        vw = b2 * vw + (1 - b2) * G * G
        W -= 0.03 * (mw / (1 - b1**t)) / (np.sqrt(vw / (1 - b2**t)) + 1e-8)

    def choose(x):
        F = features(x)
        return int(np.argmax(F @ W.T))

    return choose
