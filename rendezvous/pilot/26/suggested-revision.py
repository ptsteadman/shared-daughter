import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)

    def feats(P):
        tf, ta = P[..., 0], P[..., 1]
        wf, wa = P[..., 2], P[..., 3]
        rd = P[..., 4]
        r0 = (rd == 0).astype(np.float64)
        r2 = (rd == 2).astype(np.float64)
        return np.stack([
            np.ones_like(tf), tf, ta, wf, wa, rd,
            tf + wf, ta + wa, np.maximum(tf + wf, ta + wa),
            np.abs((tf + wf) - (ta + wa)), r0, r2
        ], axis=-1)

    F = feats(X).reshape(-1, 12)
    t = np.minimum(Y[..., 0], Y[..., 1]).reshape(-1)
    A = F.T @ F + 1e-3 * np.eye(F.shape[1])
    w = np.linalg.solve(A, F.T @ t)

    def choose(row):
        row = np.asarray(row)
        bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        P = row[5:125].reshape(24, 5).astype(np.float64)
        own = np.clip(row[125:149].astype(np.float64), 0, 100)
        base = np.clip(feats(P).reshape(24, 12) @ w, 0, 100)

        if bits <= 0:
            if phase == 0:
                return 0
            return int(np.argmax(base - 1e-9 * np.arange(24)))

        qb = bits - 5
        levels = (1 << qb) if qb > 0 else 1

        if phase == 0:
            if bits < 5:
                return 0
            # Propose the site best for the match given what I know:
            # my own readiness vs public estimate of partner's value.
            sc = np.minimum(own, base) - 1e-9 * np.arange(24)
            site = int(np.argmax(sc))
            msg = site & 31
            if qb > 0:
                q = int(round(float(own[site]) / 100.0 * (levels - 1)))
                q = max(0, min(levels - 1, q))
                msg |= q << 5
            return int(msg & ((1 << bits) - 1))

        # Phase 1: decode using only common information (public + messages).
        def decode(mi):
            p = mi & 31
            if p >= 24:
                return None, 0.0
            if qb > 0 and levels > 1:
                q = (mi >> 5) & (levels - 1)
                c = 100.0 * float(q) / float(levels - 1)
            else:
                c = base[p]
            return p, c

        p0, c0 = decode(m0)
        p1, c1 = decode(m1)

        cand = {}
        if p0 is not None and p0 == p1:
            cand[p0] = min(c0, c1)
        else:
            if p0 is not None:
                cand[p0] = min(c0, base[p0])
            if p1 is not None:
                cand[p1] = min(c1, base[p1])

        # Public fallback candidate (in case messages are uninformative).
        pf = int(np.argmax(base - 1e-9 * np.arange(24)))
        if pf not in cand:
            cand[pf] = base[pf]

        best, bestv = -1, -1.0
        for s in sorted(cand.keys()):
            if cand[s] > bestv + 1e-12:
                best, bestv = s, cand[s]
        return int(best)

    return choose
