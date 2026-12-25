import numpy as np

def fit(X, Y):
    def choose(x):
        a = np.asarray(x, dtype=np.int64).copy()
        good = a[:, 0] >= 0
        if not np.any(good):
            return 0
        e = a[good]
        # Directions give vectors from b to a: N,E,S,W.
        vec = np.array([[0, 1], [1, 0], [0, -1], [-1, 0]], dtype=np.int64)

        best_i, best_s = 0, -10**9
        for k in range(len(e)):
            u, d, v = map(int, e[k])
            w = vec[d]
            s = 0
            # A path edge must touch the canonical start or destination.
            s += 12 * int(u == 0 or v == 0)
            s += 12 * int(u == 1 or v == 1)
            s += 30 * int((u == 0 and v != 1) or (v == 0 and u != 1))
            s += 30 * int((u == 1 and v != 0) or (v == 1 and u != 0))

            # Prefer an edge whose other endpoint is shared, forming a plausible
            # two-edge connection, and whose orientation points toward 1/from 0.
            for j in range(len(e)):
                if j == k:
                    continue
                u2, d2, v2 = map(int, e[j])
                w2 = vec[d2]
                shared = len({u, v} & {u2, v2})
                s += 3 * shared
                if shared:
                    # Same-oriented adjacent edges make a straighter candidate path.
                    s += int(np.dot(w, w2))
                if (0 in (u2, v2) and 1 in (u, v)) or (1 in (u2, v2) and 0 in (u, v)):
                    s += 20

            # Mild deterministic geometric tie-breaks.
            s += 2 * int(abs(w[0]) + abs(w[1]) == 1)
            s -= int(k)  # stable, fixed tie-break
            if s > best_s:
                best_s, best_i = s, k

        return int(np.flatnonzero(good)[best_i])
    return choose
