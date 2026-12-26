import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    n, S, F = X.shape
    assert S == 24 and F == 5

    # Shared public-only ridge model: role readiness from public features.
    A = X.reshape(n * S, F).astype(np.float64)
    A = np.concatenate([A, np.ones((A.shape[0], 1), dtype=np.float64)], axis=1)
    T = Y.reshape(n * S, 2).astype(np.float64)
    W = np.linalg.lstsq(A, T, rcond=None)[0]  # (6,2)

    # Common priors from practice: mean matched value and best joint site.
    mins = np.minimum(Y[:, :, 0], Y[:, :, 1]).astype(np.float64)
    site_prior = mins.mean(axis=0)
    fallback = int(np.argmax(site_prior))

    def predict_public(pub):
        P = pub.astype(np.float64)
        P = np.concatenate([P, np.ones((S, 1), dtype=np.float64)], axis=1)
        return np.clip(P @ W, 0.0, 100.0)

    def quant(v, qbits):
        v = int(np.clip(v, 0, 100))
        if qbits <= 0:
            return 0
        levels = (1 << qbits) - 1
        return int((v * levels + 50) // 100)

    def dequant(q, qbits):
        if qbits <= 0:
            return 50
        levels = (1 << qbits) - 1
        return int((int(q) * 100 + levels // 2) // levels)

    def common_score(site, self_val, pred):
        # site: proposed site; self_val: proposer's (decoded) value or None.
        # Deterministic common-knowledge score of matching at `site`.
        pf = float(pred[site, 0])
        pa = float(pred[site, 1])
        if self_val is None:
            base = min(pf, pa)
        else:
            # Caller indicates which role proposed via pred swap; handled outside.
            base = self_val
        return base + 0.01 * float(site_prior[site])

    def choose(row):
        row = np.asarray(row, dtype=np.int64)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        msg0 = int(row[3]); msg1 = int(row[4])
        pub = row[5:125].reshape(24, 5)
        own = np.clip(row[125:149].astype(np.int64), 0, 100)

        if phase == 0:
            if bits < 5:
                return 0
            pred = predict_public(pub)
            other = pred[:, 1 - role]  # predicted teammate readiness
            # Propose site maximizing predicted matched payoff min(own, other).
            est = np.minimum(own.astype(np.float64), other)
            site = int(np.argmax(est))
            qbits = bits - 5
            return int(site | (quant(int(own[site]), qbits) << 5))

        # Phase 1.
        if bits < 5:
            return fallback

        qbits = bits - 5
        mask = (1 << qbits) - 1 if qbits > 0 else 0
        s0 = msg0 & 31; v0 = dequant((msg0 >> 5) & mask, qbits)
        s1 = msg1 & 31; v1 = dequant((msg1 >> 5) & mask, qbits)
        if s0 == s1:
            return int(s0)

        pred = predict_public(pub)
        pf = pred[:, 0]; pa = pred[:, 1]

        # Candidate scores from common info only:
        # s0: fire's actual v0, ambulance predicted.
        c0 = min(float(v0), float(pf[s0] * 0 + pa[s0]))
        # s1: ambulance's actual v1, fire predicted.
        c1 = min(float(pf[s1]), float(v1))
        # fallback: both predicted (public only).
        cb = min(float(pf[fallback]), float(pa[fallback]))

        cands = [(s0, c0), (s1, c1), (fallback, cb)]
        best_site = None; best_key = None
        for s, c in cands:
            key = (c + 0.01 * float(site_prior[s]), -s)
            if best_key is None or key > best_key:
                best_key = key; best_site = s
        return int(best_site)

    return choose
