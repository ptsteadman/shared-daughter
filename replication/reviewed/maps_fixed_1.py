import numpy as np


def fit(X, Y):
    def choose(x):
        a = np.asarray(x)
        for i in range(a.shape[0]):
            e = a[i]
            if e[0] != -1 and (0 in e or 1 in e):
                return int(i)
        return 0

    return choose
