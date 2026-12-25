import numpy as np

def fit(X, Y):
    # Make the rule invariant to the unordered presentation of the three edges.
    P = np.array([
        [0, 1, 2], [0, 2, 1], [1, 0, 2],
        [1, 2, 0], [2, 0, 1], [2, 1, 0]
    ], dtype=np.int8)
    Z = np.asarray(X, dtype=np.int8).reshape(len(X), 3, 3)
    labels = np.asarray(Y, dtype=np.int8)
    A = Z[:, P, :].reshape(-1, 9)          # six permutations per example
    L = P[np.arange(6), labels[:, None]].reshape(-1)

    def choose(x):
        q = np.asarray(x, dtype=np.int8).reshape(1, 9)
        d = np.count_nonzero(A != q, axis=1)
        k = min(15, len(d))
        near = np.argpartition(d, k - 1)[:k]
        # Prefer small distances; break ties deterministically by vote/index.
        order = np.lexsort((near, d[near]))
        near = near[order]
        best_d = d[near[0]]
        tied = near[d[near] == best_d]
        counts = np.bincount(L[tied], minlength=3)
        return int(np.argmax(counts))

    return choose
