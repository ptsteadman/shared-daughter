import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    n = X.shape[0]

    def features(A):
        c = A.astype(np.float64, copy=False)
        z = (c - c.mean(axis=1, keepdims=True)) / (c.std(axis=1, keepdims=True) + 1e-8)
        s = c.sum(axis=2)
        d = c[..., 0] - c[..., 1]
        zs = (s - s.mean(axis=1, keepdims=True)) / (s.std(axis=1, keepdims=True) + 1e-8)
        zd = (d - d.mean(axis=1, keepdims=True)) / (d.std(axis=1, keepdims=True) + 1e-8)
        order = np.argsort(np.argsort(s, axis=1), axis=1)
        r = (order / 19.0 - 0.5)
        z0, z1 = z[..., 0], z[..., 1]
        b = np.stack((z0, z1, zs, zd, z0*z1, z0*z0, z1*z1, zs*zs,
                      r, r*r, np.abs(zd), np.minimum(z0, z1)), axis=2)
        ids = np.zeros(A.shape[:2] + (20, 5))
        q = np.stack((np.ones_like(zs), zs, z0, z1, r), axis=2)
        ids[np.arange(20)[None, :], :] = 0
        idx = np.arange(A.shape[0])[:, None]
        ids[idx, np.arange(20)[None, :]] = q
        return np.concatenate((b, ids.reshape(A.shape[0], 20, 100)), axis=2)

    F = features(X).reshape(-1, X.shape[1] and 112)
    T = (Y - Y.mean(axis=1, keepdims=True)).reshape(-1)
    mu = F.mean(axis=0)
    sd = F.std(axis=0) + 1e-8
    Z = (F - mu) / sd

    rng = np.random.default_rng(1729)
    p = rng.permutation(n)
    tr, va = p[:int(.8*n)], p[int(.8*n):]
    sl_tr = np.r_[tuple(np.arange(20*i, 20*(i+1)) for i in tr)].ravel()
    best = (None, -1.0)
    for lam in (0.3, 1.0, 3.0, 10.0, 30.0, 100.0):
        A = Z[sl_tr].T @ Z[sl_tr]
        A.flat[::A.shape[0]+1] += lam * len(sl_tr)
        w0 = np.linalg.solve(A, Z[sl_tr].T @ np.repeat(Y[tr] - Y[tr].mean(1)[:,None], 20))
        S = ((features(X[va]) - mu) / sd) @ w0
        hit = (Y[va, np.argmax(S, axis=1)].mean())
        if hit > best[1]:
            best = (w0, hit)
    w0 = best[0]
    A = Z.T @ Z
    A.flat[::A.shape[0]+1] += 10.0 * len(Z)
    w = np.linalg.solve(A, Z.T @ T) * 0.25 + w0 * 0.75

    def choose(x):
        s = ((features(np.asarray(x, dtype=np.float64)[None, :, :]) - mu) / sd)[0] @ w
        a = int(np.argmax(s))
        b = int(np.argmax(np.where(np.arange(20) == a, -np.inf, s)))
        return (a, b) if a != b else (a, (a + 1) % 20)

    return choose
