import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64).copy()
    Y = np.asarray(Y, dtype=np.int64).copy()
    A = X.reshape(len(X), -1) + 1

    # Memorize complete views; use the majority label for collisions.
    p6 = (6 ** np.arange(8, -1, -1, dtype=np.int64))
    C = A @ p6
    U, inv = np.unique(C, return_inverse=True)
    votes = np.zeros((len(U), 3), dtype=np.int64)
    for i, y in enumerate(Y):
        votes[inv[i], y] += 1
    best = np.argmax(votes, axis=1)
    table = dict(zip(U.tolist(), best.tolist()))

    def choose(x):
        z = np.asarray(x, dtype=np.int64).reshape(-1) + 1
        c = int(z @ p6)
        got = table.get(c)
        if got is not None:
            return int(got)

        # Deterministic k-nearest-neighbor fallback over categorical cells.
        # Directions and padding are weighted slightly higher than room IDs.
        d = (A != z).astype(np.int16)
        w = np.array([2, 3, 2] * 3, dtype=np.int16)
        s = d @ w
        k = min(25, len(s))
        ind = np.argpartition(s, k - 1)[:k]
        ind = ind[np.argsort(s[ind], kind="stable")]
        near = Y[ind]
        counts = np.bincount(near, minlength=3)
        return int(np.argmax(counts))

    return choose
