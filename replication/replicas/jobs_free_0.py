def fit(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=int)
    own = X[:, :, 0].copy()
    est = X[:, :, 1].copy()
    n = len(Y)
    rows = np.arange(n)[:, None]

    def score_hit(w):
        s = own + w * est
        top2 = np.argsort(s, axis=1, kind="stable")[:, :2]
        return (Y[rows, top2]).max(axis=1).mean()

    # coarse-to-fine deterministic search over partner-estimate weight
    best_w, best = 1.0, -1.0
    lo, hi = 0.0, 3.0
    for _ in range(3):
        for w in np.linspace(lo, hi, 41):
            h = score_hit(w)
            if h > best:
                best, best_w = h, float(w)
        step = (hi - lo) / 40.0
        lo, hi = max(0.0, best_w - step), best_w + step

    w = best_w

    def choose(x):
        x = np.asarray(x, dtype=float)
        s = x[:, 0] + w * x[:, 1]
        ids = np.argsort(s, kind="stable")[:2]
        return [int(ids[0]), int(ids[1])]

    return choose
