import numpy as np

def fit(X, Y):
    def choose(x):
        # Estimate each split's total cost from the two private observations.
        # Taking the two lowest estimates gives a fixed, symmetric two-ID rule.
        score = np.asarray(x, dtype=float).sum(axis=1)
        ids = np.argsort(score, kind="stable")[:2]
        return int(ids[0]), int(ids[1])
    return choose
