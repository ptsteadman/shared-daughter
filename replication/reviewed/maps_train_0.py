import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)

    def feats(A):
        A = np.asarray(A, dtype=np.int64)
        single = A.ndim == 2
        if single:
            A = A[None, :, :]
        n = A.shape[0]
        out = np.zeros((n, 3, 34), dtype=np.float64)
        val = np.zeros((n, 3), dtype=bool)
        for k in range(n):
            E = A[k]
            v = E[:, 0] >= 0
            val[k] = v
            m = int(v.sum())
            if m == 0:
                continue
            a = E[:, 0].astype(np.float64)
            b = E[:, 2].astype(np.float64)
            d = E[:, 1]
            dc = np.zeros(4)
            for j in range(3):
                if v[j] and 0 <= d[j] < 4:
                    dc[d[j]] += 1
            ma = a[v].mean()
            mb = b[v].mean()
            for i in range(3):
                if not v[i]:
                    continue
                ai, bi, di = a[i], b[i], d[i]
                f = [
                    1.0, ai, bi, ai * bi, abs(ai - bi), ai < bi,
                    ai == 0, bi == 0, ai == 1, bi == 1,
                    (ai == 0) or (bi == 0), (ai == 1) or (bi == 1),
                    (ai == 0 and bi == 1) or (ai == 1 and bi == 0),
                    m / 3.0, ai - ma, bi - mb,
                    ai == a[v].min(), bi == b[v].min(),
                    ai == a[v].max(), bi == b[v].max(),
                    dc[0] / 3.0, dc[1] / 3.0, dc[2] / 3.0, dc[3] / 3.0,
                    dc[di] / max(1, m),
                    (ai + bi), (ai - bi), (bi - ai),
                    float(di == 0), float(di == 1), float(di == 2), float(di == 3),
                    float((di == 0 and bi > ai) or (di == 2 and ai > bi) or (di == 1 and ai > bi) or (di == 3 and bi > ai)),
                ]
                out[k, i, :len(f)] = f
        return (out[0], val[0]) if single else (out, val)

    P, V = feats(X)
    M = V[..., None]
    mu = (P * M).sum((0, 1)) / np.maximum(1, M.sum((0, 1)))
    sd = np.sqrt(((P - mu) ** 2 * M).sum((0, 1)) / np.maximum(1, M.sum((0, 1)))) + 1e-6
    P = (P - mu) / sd
    rng = np.random.default_rng(7)
    w = rng.normal(0, 0.05, P.shape[2])
    b0 = np.zeros(3)
    mw = np.zeros_like(w); vw = np.zeros_like(w)
    mb = np.zeros_like(b0); vb = np.zeros_like(b0)
    t = 0
    for it in range(1600):
        t += 1
        S = P @ w + b0
        S = np.where(V, S, -1e9)
        S -= S.max(1, keepdims=True)
        E = np.exp(S)
        E = np.where(V, E, 0.0)
        Q = E / E.sum(1, keepdims=True)
        T = np.zeros_like(Q)
        T[np.arange(len(Y)), Y] = 1.0
        G = (Q - T) / len(Y)
        gw = (P * M * G[..., None]).sum((0, 1)) + 1e-4 * w
        gb = G.sum(0)
        mw = .9 * mw + .1 * gw; vw = .999 * vw + .001 * gw * gw
        mb = .9 * mb + .1 * gb; vb = .999 * vb + .001 * gb * gb
        lr = 0.03 * (0.995 ** (it // 200))
        w -= lr * (mw / (1 - .9 ** t)) / (np.sqrt(vw / (1 - .999 ** t)) + 1e-8)
        b0 -= lr * (mb / (1 - .9 ** t)) / (np.sqrt(vb / (1 - .999 ** t)) + 1e-8)

    def choose(x):
        p, v = feats(x)
        if not v.any():
            return 0
        s = ((p - mu) / sd) @ w + b0
        s = np.where(v, s, -np.inf)
        return int(np.argmax(s))

    return choose
