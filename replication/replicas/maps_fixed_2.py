import numpy as np


def fit(X, Y):
    def choose(x):
        best = -1
        best_key = None
        for i in range(x.shape[0]):
            e = x[i]
            if int(e[0]) < 0:
                continue
            a, d, b = int(e[0]), int(e[1]), int(e[2])
            z0 = 1 if a == 0 or b == 0 else 0
            z1 = 1 if a == 1 or b == 1 else 0
            lo, hi = (a, b) if a < b else (b, a)
            key = (z0, z1, 0 <= d <= 3, -lo, -hi, -i)
            if best_key is None or key > best_key:
                best_key = key
                best = i
        return best if best >= 0 else 0

    return choose
