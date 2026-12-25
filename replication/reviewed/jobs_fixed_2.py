import numpy as np

def fit(X, Y):
    # Fixed, training-free rule: rank splits by predicted total cost.
    def choose(x):
        s = np.asarray(x, dtype=float)[:, 0] + np.asarray(x, dtype=float)[:, 1]
        # Stable deterministic tie-breaking by split ID.
        order = np.lexsort((np.arange(20), s))
        return int(order[0]), int(order[1])
    return choose
