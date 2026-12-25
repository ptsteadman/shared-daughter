import numpy as np

def fit(X, Y):
    def choose(x):
        # Estimated total cost per split: own actual + estimate of partner's.
        # Both bidders rank identically, so their top-2 sets overlap whenever
        # the shared noisy ranking places the same IDs in the top two.
        t = x[:, 0] + x[:, 1]
        # Stable argsort: deterministic index tie-breaking, identical for both.
        order = np.argsort(t, kind="stable")
        return [int(order[0]), int(order[1])]
    return choose
