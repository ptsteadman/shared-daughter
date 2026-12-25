import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x, dtype=float).reshape(20, 2)
        s = a[:, 0] + a[:, 1]
        s = np.where(np.isfinite(s), s, np.inf)
        o = np.argsort(s, kind="mergesort")
        return [int(o[0]), int(o[1])]
    return choose
