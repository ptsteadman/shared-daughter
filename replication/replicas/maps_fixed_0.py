import numpy as np

def fit(X, Y):
    def choose(x):
        # The two edges on the route are identifiable locally by their
        # endpoint at the globally named start (0) or destination (1).
        for room in (0, 1):
            for i, e in enumerate(x):
                if e[0] >= 0 and room in (int(e[0]), int(e[2])):
                    return i
        # Deterministic fallback: first non-padded edge.
        for i, e in enumerate(x):
            if e[0] >= 0:
                return i
        return 0
    return choose
