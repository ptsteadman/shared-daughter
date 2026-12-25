import numpy as np

def fit(X, Y):
    # Fixed decision rule (no learning from X, Y).
    # Score each split by own actual cost plus a shrunken version of the
    # noisy partner-cost estimate. Shrinking denoises the public estimate
    # while keeping both bidders' rankings highly correlated, maximizing
    # the chance their two chosen IDs overlap at the true cheapest split.
    W = 0.5  # trust weight on the noisy partner estimate

    def choose(x):
        x = np.asarray(x, dtype=float)
        own = x[:, 0]
        partner = x[:, 1]
        # Robustly center/scale the noisy estimate, then shrink it.
        med = np.median(partner)
        mad = np.median(np.abs(partner - med)) + 1e-12
        pn = med + W * (partner - med)
        pn = med + W * mad * np.tanh((pn - med) / mad)  # clip outliers
        score = own + pn
        order = np.argsort(score, kind="stable")
        a, b = int(order[0]), int(order[1])
        if a == b:  # safety, cannot happen with distinct order
            b = int(order[1] if order[1] != a else order[2])
        return np.array([a, b], dtype=int)

    return choose
