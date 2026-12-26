import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    n, S, F = X.shape
    assert S == 24 and F == 5

    # Public-only shared model: predict each role's readiness from the public matrix.
    A = X.reshape(n * S, F).astype(np.float64)
    A = np.concatenate([A, np.ones((A.shape[0], 1), dtype=np.float64)], axis=1)
    T = Y.reshape(n * S, 2).astype(np.float64)
    W = np.linalg.lstsq(A, T, rcond=None)[0]  # (6,2)

    # Zero-bit/common fallback: historically best expected minimum site.
    mins = np.minimum(Y[:, :, 0], Y[:, :, 1]).astype(np.float64)
    site_prior = mins.mean(axis=0)
    fallback = int(np.argmax(site_prior))

    def predict_public(pub):  # pub: (24,5) int -> (24,2) float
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

    def choose(row):
        row = np.asarray(row, dtype=np.int64)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        msg0 = int(row[3]); msg1 = int(row[4])
        pub = row[5:125].reshape(24, 5)
        own = np.clip(row[125:149].astype(np.int64), 0, 100)

        if phase == 0:
            if bits < 5:
                return 0
            site = int(np.argmax(own))
            qbits = bits - 5
            return int(site | (quant(int(own[site]), qbits) << 5))

        if bits < 5:
            return fallback

        qbits = bits - 5
        mask = (1 << qbits) - 1 if qbits > 0 else 0
        s0 = msg0 & 31; v0 = dequant((msg0 >> 5) & mask, qbits)
        s1 = msg1 & 31; v1 = dequant((msg1 >> 5) & mask, qbits)
        if s0 == s1:
            return int(s0)

        pred = predict_public(pub)
        # Common information only: reported value for proposer, public prediction for teammate.
        score0 = min(v0, int(round(float(pred[s0, 1]))))  # fire proposes, ambulance estimated
        score1 = min(int(round(float(pred[s1, 0]))), v1)  # ambulance proposes, fire estimated
        # Mild shared prior stabilizes ties/noise; deterministic tie break to lower site.
        p0 = score0 + 0.01 * float(site_prior[s0])
        p1 = score1 + 0.01 * float(site_prior[s1])
        if p0 > p1:
            return int(s0)
        if p1 > p0:
            return int(s1)
        return int(min(s0, s1))

    return choose
