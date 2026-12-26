import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    n = X.shape[0]

    def feats(P):
        # P: (..., 5) public matrix -> engineered features
        t0 = P[..., 0]; t1 = P[..., 1]
        w0 = P[..., 2]; w1 = P[..., 3]
        r = P[..., 4]
        cols = [
            np.ones_like(t0), t0, t1, w0, w1, r,
            r * t0, r * t1, r * w0, r * w1,
            t0 + w0, t1 + w1,
        ]
        return np.stack(cols, axis=-1)

    F = feats(X)                      # (n,24,12)
    k = F.shape[-1]
    Ff = F.reshape(-1, k)
    lam = 5.0
    A = Ff.T @ Ff + lam * np.eye(k)
    W0 = np.linalg.solve(A, Ff.T @ Y[:, :, 0].reshape(-1))
    W1 = np.linalg.solve(A, Ff.T @ Y[:, :, 1].reshape(-1))

    def band(r):
        return int(np.clip(float(r) // 13.0, 0, 7))

    def choose(row):
        row = np.asarray(row)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        pub = row[5:125].reshape(24, 5).astype(np.float64)
        own = row[125:149].astype(np.float64)

        Fe = feats(pub)               # (24,12)
        p0 = np.clip(Fe @ W0, 0, 100)
        p1 = np.clip(Fe @ W1, 0, 100)
        other = 1 - role
        pred_other = p1 if role == 0 else p0

        pub_site = int(np.argmax(np.minimum(p0, p1)))

        if phase == 0:
            if bits < 5:
                return 0
            vals = np.minimum(own, pred_other)
            order = np.argsort(-vals, kind="stable")
            s1 = int(order[0]); s2 = int(order[1])
            if bits >= 16:
                msg = (s1 << 11) | (band(own[s1]) << 8) | (s2 << 3) | band(own[s2])
            else:
                msg = (s1 << 3) | band(own[s1])
            cap = (1 << bits) - 1
            return int(msg if msg <= cap else cap)

        # Phase 1: decide ONLY from shared info -> guaranteed agreement
        if bits >= 16:
            sites0 = [m0 >> 11, (m0 >> 3) & 31]
            bands0 = [(m0 >> 8) & 7, m0 & 7]
            sites1 = [m1 >> 11, (m1 >> 3) & 31]
            bands1 = [(m1 >> 8) & 7, m1 & 7]
            best_s, best_v = pub_site, -1.0
            for i in range(2):
                for j in range(2):
                    if sites0[i] == sites1[j] and sites0[i] < 24:
                        v = min(bands0[i] * 13.0 + 6.0, bands1[j] * 13.0 + 6.0)
                        if v > best_v:
                            best_v, best_s = v, sites0[i]
            return int(best_s)
        elif bits >= 5:
            s0 = m0 >> 3; s1 = m1 >> 3
            if s0 == s1 and s0 < 24:
                return int(s0)
            return pub_site
        else:
            return pub_site

    return choose
