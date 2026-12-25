import numpy as np

def fit(X, Y):
    # Fixed decision rule: rank splits by estimated total cost
    # (own actual cost + noisy public estimate of partner's cost).
    # The public estimate is a shared coordination signal, so both
    # bidders tend to agree on the lowest estimated-total-cost IDs.
    # Offer the two cheapest by this score to maximize the chance
    # that the common set contains the true global minimum.
    def choose(x):
        s = x[:, 0] + x[:, 1]
        a = int(np.argmin(s))
        s2 = s.copy()
        s2[a] = np.inf
        b = int(np.argmin(s2))
        return [a, b]
    return choose
