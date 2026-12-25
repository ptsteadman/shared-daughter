import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x, dtype=float)
        score = a[:, 0] + a[:, 1]
        order = np.lexsort((np.arange(a.shape[0]), score))
        return [int(order[0]), int(order[1])]
    return choose
