import numpy as np


def fit(X, Y):
    def choose(x):
        a = np.asarray(x)
        endpoints = (a[:, 0] == 0) | (a[:, 0] == 1) | (a[:, 2] == 0) | (a[:, 2] == 1)
        valid = np.any(a != -1, axis=1)
        hits = np.flatnonzero(endpoints & valid)
        if hits.size:
            return int(hits[0])
        valid_hits = np.flatnonzero(valid)
        return int(valid_hits[0]) if valid_hits.size else 0

    return choose
