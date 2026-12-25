def fit(X, Y):
    X = np.asarray(X, dtype=np.float32)
    Y = np.asarray(Y, dtype=np.float32)
    n = X.shape[0]
    ids = np.arange(20)

    def features(A):
        c, q = A[..., 0], A[..., 1]
        s = c + q
        def z(v):
            m = v.mean(axis=1, keepdims=True)
            d = v.std(axis=1, keepdims=True)
            return (v - m) / (d + 1e-6)
        zc, zq, zs = z(c), z(q), z(s)
        gap = s - s.min(axis=1, keepdims=True)
        gn = gap / (s.std(axis=1, keepdims=True) + 1e-6)
        lg = np.log1p(gn)
        base = np.stack((np.ones_like(zs), zs, zc, zq,
                         zs*zs, gn, lg, (gap < 1e-7).astype(np.float32)), 2)
        F = np.zeros((A.shape[0], 20, 68), dtype=np.float32)
        F[..., :8] = base
        F[..., 8:28] = np.eye(20, dtype=np.float32)[None, :, :]
        F[..., 28:48] = np.eye(20, dtype=np.float32)[None, :, :] * zs[..., None]
        F[..., 48:68] = np.eye(20, dtype=np.float32)[None, :, :] * gn[..., None]
        return F

    F = features(X)
    T = Y / np.maximum(Y.sum(axis=1, keepdims=True), 1.0)
    W = np.zeros((68, 20), dtype=np.float32)
    m1 = np.zeros_like(W)
    m2 = np.zeros_like(W)
    rng = np.random.default_rng(202405)
    W += rng.normal(0.0, 0.001, W.shape).astype(np.float32)

    for it in range(1, 901):
        S = np.einsum('nkd,dc->nkc', F, W)
        S -= S.max(axis=1, keepdims=True)
        P = np.exp(S, dtype=np.float32)
        P /= P.sum(axis=1, keepdims=True)
        G = np.einsum('nkd,nkc->dc', F, (P - T) / n) + 2e-5 * W
        m1 = 0.9 * m1 + 0.1 * G
        m2 = 0.999 * m2 + 0.001 * G * G
        a = m1 / (1.0 - 0.9 ** it)
        b = m2 / (1.0 - 0.999 ** it)
        W -= 0.025 * a / (np.sqrt(b) + 1e-8)

    def choose(x):
        A = np.asarray(x, dtype=np.float32)
        S = features(A[None])[0] @ W
        return [int(v) for v in np.argsort(-S.max(axis=1), kind='stable')[:2]]

    return choose
