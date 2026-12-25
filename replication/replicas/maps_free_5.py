import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int32)
    Y = np.asarray(Y, dtype=np.int64)
    n = len(Y)
    Z = X.reshape(n, -1).astype(np.float32)

    # Deterministic, scale-free extra features.
    a, d, b = X[:, :, 0], X[:, :, 1], X[:, :, 2]
    E = [
        (a == 0), (a == 1), (b == 0), (b == 1),
        (a < b), (a - b), (b - a)
    ]
    Z = np.concatenate([Z] + [v.reshape(n, -1).astype(np.float32) for v in E], 1)

    rng = np.random.default_rng(123456789)
    nclass = max(3, int(Y.max()) + 1)
    ntrees, maxdepth, minleaf, tries = 120, 9, 8, 32
    trees = []

    def build(idx, depth):
        counts = np.bincount(Y[idx], minlength=nclass).astype(np.float32)
        if depth >= maxdepth or len(idx) < 2 * minleaf or counts.max() == len(idx):
            return counts / max(1.0, counts.sum())
        nf = Z.shape[1]
        best = None
        bestscore = 1e100
        # Randomly chosen features/thresholds make a compact extra-trees forest.
        fs = rng.integers(0, nf, tries)
        for f in fs:
            v = Z[idx, f]
            lo, hi = v.min(), v.max()
            if lo == hi:
                continue
            t = float(rng.uniform(lo, hi))
            left = v <= t
            nl = int(left.sum())
            nr = len(idx) - nl
            if nl < minleaf or nr < minleaf:
                continue
            cl = np.bincount(Y[idx[left]], minlength=nclass)
            cr = counts - cl
            score = (nl * (1.0 - ((cl / nl) ** 2).sum()) +
                     nr * (1.0 - ((cr / nr) ** 2).sum())) / len(idx)
            if score < bestscore:
                bestscore = score
                best = (f, t, idx[left], idx[~left])
        if best is None:
            return counts / max(1.0, counts.sum())
        f, t, li, ri = best
        return (f, t, build(li, depth + 1), build(ri, depth + 1))

    for _ in range(ntrees):
        idx = rng.integers(0, n, n)
        trees.append(build(idx, 0))

    def choose(x):
        x = np.asarray(x, dtype=np.int32)
        a, d, b = x[:, 0], x[:, 1], x[:, 2]
        z = np.concatenate([
            x.reshape(-1).astype(np.float32),
            (a == 0).astype(np.float32), (a == 1).astype(np.float32),
            (b == 0).astype(np.float32), (b == 1).astype(np.float32),
            (a < b).astype(np.float32), (a - b).astype(np.float32),
            (b - a).astype(np.float32)
        ])
        votes = np.zeros(nclass, dtype=np.float32)
        for tree in trees:
            while isinstance(tree, tuple):
                tree = tree[2] if z[tree[0]] <= tree[1] else tree[3]
            votes += tree
        return int(np.argmax(votes[:3]))

    return choose
