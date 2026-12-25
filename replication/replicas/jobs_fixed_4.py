import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x, dtype=float)
        s = a[:, 0] + a[:, 1]
        k = np.argsort(s, kind="stable")[:2]
        return int(k[0]), int(k[1])
    return choose
