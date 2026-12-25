import numpy as np


def fit(X, Y):
    # The practice data is intentionally unused.  A route edge in a two-edge
    # route must touch either the start (0) or destination (1).  Prefer such
    # an edge; use a fixed tie-break based on its other room and direction.
    def choose(x):
        a = np.asarray(x, dtype=np.int64)
        best = -1
        best_score = None

        for i, e in enumerate(a):
            if e[0] < 0:
                continue

            u, d, v = int(e[0]), int(e[1]), int(e[2])
            endpoints = (u == 0 or v == 0) + (u == 1 or v == 1)

            # A direct 0--1 edge cannot be one edge of a genuine two-edge
            # route, so rank it below ordinary endpoint-incident candidates.
            direct = (u in (0, 1) and v in (0, 1))

            # Normalize the edge to point away from a route endpoint when
            # possible.  Opposite compass directions have the same geometry,
            # so use their minimum as an orientation-invariant tie-break.
            od = (d + 2) & 3
            orientation = min(d, od)
            other = v if u in (0, 1) else u

            score = (endpoints, -direct, -other, -orientation, -i)
            if best_score is None or score > best_score:
                best_score = score
                best = i

        return int(best if best >= 0 else 0)

    return choose
