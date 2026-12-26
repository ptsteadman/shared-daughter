import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    n = X.shape[0]

    def feats(P):
        # P: (...,24,5) -> (...,24,11)
        tf, ta = P[..., 0], P[..., 1]
        wf, wa = P[..., 2], P[..., 3]
        rd = P[..., 4]
        z = np.zeros_like(rd)
        r0 = (rd == 0).astype(np.float64)
        r1 = (rd == 1).astype(np.float64)
        r2 = (rd == 2).astype(np.float64)
        return np.stack([
            np.ones_like(tf), tf, ta, wf, wa, rd,
            tf + wf, ta + wa, np.abs((tf + wf) - (ta + wa)), r0 + z, r1 + z, r2 + z
        ], axis=-1)

    F = feats(X).reshape(-1, 12)
    t = np.minimum(Y[..., 0], Y[..., 1]).reshape(-1)
    lam = 1e-3
    A = F.T @ F + lam * np.eye(F.shape[1])
    b = F.T @ t
    w = np.linalg.solve(A, b)

    def choose(row):
        row = np.asarray(row)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        P = row[5:125].reshape(24, 5).astype(np.float64)
        own = np.clip(row[125:149].astype(np.float64), 0, 100)
        base = feats(P).reshape(24, 12) @ w
        base = np.clip(base, 0, 100)

        if bits <= 0:
            if phase == 0:
                return 0
            s = base - 1e-9 * np.arange(24)
            return int(np.argmax(s))

        if phase == 0:
            if bits < 5:
                return 0
            site = int(np.argmax(own - 1e-9 * np.arange(24)))
            qb = bits - 5
            if qb <= 0:
                return int(site & ((1 << bits) - 1))
            levels = 1 << qb
            q = int(round(float(own[site]) / 100.0 * (levels - 1)))
            q = max(0, min(levels - 1, q))
            msg = (site & 31) | (q << 5)
            return int(msg & ((1 << bits) - 1))

        # phase 1: common information only
        s = base.copy()
        if bits >= 5:
            qb = bits - 5
            levels = (1 << qb) if qb > 0 else 1
            for mi in (m0, m1):
                p = mi & 31
                if p < 24:
                    conf = 50.0
                    if qb > 0 and levels > 1:
                        q = (mi >> 5) & (levels - 1)
                        conf = 100.0 * float(q) / float(levels - 1)
                    # Deterministic hint: a confident proposal raises that site.
                    s[p] = np.maximum(s[p], 0.55 * base[p] + 0.45 * conf)
                    # Mild common bonus for endorsement, still lexicographic.
                    s[p] += 2.0
        s = np.clip(s, 0, 130) - 1e-9 * np.arange(24)
        return int(np.argmax(s))

    return choose
