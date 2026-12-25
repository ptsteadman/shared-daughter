import numpy as np

def fit(X, Y):
    def choose(x):
        e = np.asarray(x, dtype=np.int64)
        v = (e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 2] >= 0)
        n = int(v.sum())
        if n <= 1:
            return int(np.argmax(v)) if n else 0
        best, bs = 0, -10**9
        for i in range(3):
            if not v[i]:
                continue
            a, d, b = map(int, e[i])
            hit0 = a == 0 or b == 0
            hit1 = a == 1 or b == 1
            s = 0
            if hit0 and hit1:
                s = 1000
            elif hit0 or hit1:
                s = 500
                o = b if a in (0, 1) else a
                s += (o == 2) * 40 + (o == 3) * 18 - min(max(o, 0), 99)
                s += (hit0 * 2 + hit1) * 3
            else:
                s -= min(a, b) + max(a, b) * 2
            s += (3 - i) * 1e-3
            if s > bs:
                bs, best = s, i
        return int(best)
    return choose
