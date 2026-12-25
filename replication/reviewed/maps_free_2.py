import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float32)
    Y = np.asarray(Y, dtype=np.int64)

    def features(A):
        A = np.asarray(A, dtype=np.float32)
        single = A.ndim == 2
        if single:
            A = A[None, :, :]
        valid = (A[:, :, 0] >= 0).astype(np.float32)
        ids = A[:, :, [0, 2]].copy()
        ids[~valid.astype(bool)] = -1.0
        d = A[:, :, 1].astype(np.int64)
        dirs = (d[..., None] == np.arange(4)).astype(np.float32)
        dirs[~valid.astype(bool)] = 0.0
        Z = np.concatenate([ids, dirs, valid[..., None]], axis=2)
        Z = Z.reshape(len(A), -1)
        return Z[0] if single else Z

    F = features(X)
    # Standardize only the room-ID coordinates; leave indicators unchanged.
    idcols = np.array([0, 1, 7, 8, 14, 15])
    mu = F[:, idcols].mean(axis=0)
    sd = F[:, idcols].std(axis=0) + 1e-3
    F[:, idcols] = (F[:, idcols] - mu) / sd
    F = np.ascontiguousarray(F)
    k = min(25, len(Y))

    def choose(x):
        z = features(np.array(x, copy=True)).astype(np.float32)
        z[idcols] = (z[idcols] - mu) / sd
        dist = ((F - z) ** 2).sum(axis=1)
        p = np.argpartition(dist, k - 1)[:k]
        p = p[np.argsort(dist[p], kind="stable")]
        weight = 1.0 / np.sqrt(dist[p] + 1e-6)
        scores = np.bincount(Y[p], weights=weight, minlength=3)
        ans = int(np.argmax(scores))
        if ans >= len(x) or int(np.asarray(x)[ans, 0]) < 0:
            ans = 0
        return ans

    return choose
