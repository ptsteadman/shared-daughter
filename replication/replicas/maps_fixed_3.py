import numpy as np

def fit(X, Y):
    # Fixed rule: the true path connects room 0 to room 1, so each scout's
    # path edge must be incident to room 0 or room 1 (distractors are not).
    # Choose the first valid (non-padded) edge containing 0 or 1.
    def choose(x):
        best = -1
        for i in range(x.shape[0]):
            a, d, b = int(x[i, 0]), int(x[i, 1]), int(x[i, 2])
            if a == -1 and b == -1:
                continue
            if a == 0 or b == 0 or a == 1 or b == 1:
                # prefer edges touching 0 or 1; an edge touching both
                # endpoints of the two-edge path context is strongest
                score = (a in (0, 1)) + (b in (0, 1))
                if best < 0 or score > best_score:
                    best = i
                    best_score = score
        if best >= 0:
            return best
        # fallback: first non-padded edge
        for i in range(x.shape[0]):
            if not (int(x[i, 0]) == -1 and int(x[i, 2]) == -1):
                return i
        return 0

    return choose
