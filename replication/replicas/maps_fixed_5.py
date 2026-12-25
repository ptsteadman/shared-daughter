import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x)
        valid = [i for i in range(a.shape[0]) if not np.array_equal(a[i], [-1, -1, -1])]
        if not valid:
            return 0
        for room in (0, 1):
            hits = [i for i in valid if a[i, 0] == room or a[i, 2] == room]
            if hits:
                return int(hits[0])
        return int(valid[0])
    return choose
