import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x, dtype=float)
        if a.ndim != 2 or a.shape[0] < 2 or a.shape[1] < 2:
            return [0, 1]
        # Rank by the best available prediction of total cost:
        # own actual cost plus the public estimate of partner cost.
        score = a[:, 0] + a[:, 1]
        order = np.argsort(score, kind="stable")
        return [int(order[0]), int(order[1])]
    return choose
