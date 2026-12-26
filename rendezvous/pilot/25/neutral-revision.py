import numpy as np


def fit(X, Y):
    X = np.asarray(X); Y = np.asarray(Y)
    road = X[:, :, 4].astype(np.float64).ravel()

    def features(t, w, r):
        return np.stack([np.ones_like(t), t, w, r,
                         t * r, w * r, t * w, t * t, w * w], axis=1)

    coefs = []
    for r_ in range(2):
        t = X[:, :, r_].astype(np.float64).ravel()
        w = X[:, :, 2 + r_].astype(np.float64).ravel()
        A = features(t, w, road)
        y = Y[:, :, r_].astype(np.float64).ravel()
        G = A.T @ A + 1e-3 * np.eye(A.shape[1])
        coefs.append(np.linalg.solve(G, A.T @ y))

    def predict(pub):
        rd = pub[:, 4].astype(np.float64)
        out = np.empty((24, 2))
        for r_ in range(2):
            t = pub[:, r_].astype(np.float64)
            w = pub[:, 2 + r_].astype(np.float64)
            out[:, r_] = np.clip(features(t, w, rd) @ coefs[r_], 0.0, 100.0)
        return out

    def layout(bits):
        if bits < 5:
            return 0, 0
        n = 1 + (1 if bits >= 16 else 0) + (1 if bits >= 26 else 0)
        q = int(max(0, min(8, (bits - 5 * n) // n)))
        while n > 1 and (5 + q) * n > bits:
            n -= 1
            q = int(max(0, min(8, (bits - 5 * n) // n)))
        return n, q

    def bucket_of(val, q):
        lev = (1 << q) - 1
        return int(np.clip(int(round(float(val) * lev / 100.0)), 0, lev))

    def bucket_val(b, q):
        return (b + 0.5) * 100.0 / ((1 << q) - 1)

    def encode(role, bits, pub, own):
        n, q = layout(bits)
        if n == 0:
            return 0
        pr = predict(pub)
        sc = np.minimum(own.astype(np.float64), pr[:, 1 - role])
        order = np.lexsort((np.arange(24), -sc))
        sites = []
        for s in order:
            if s not in sites:
                sites.append(int(s))
            if len(sites) == n:
                break
        msg = 0
        for i, s in enumerate(sites):
            sh = i * (5 + q)
            msg |= (int(s) & 31) << sh
            if q > 0:
                msg |= bucket_of(own[s], q) << (sh + 5)
        return int(msg) & ((1 << bits) - 1)

    def decode(bits, pub, m0, m1):
        pr = predict(pub)
        pub_sc = np.minimum(pr[:, 0], pr[:, 1])
        n, q = layout(bits)
        sig0 = {}; sig1 = {}
        for msg, store in ((m0, sig0), (m1, sig1)):
            for i in range(n):
                sh = i * (5 + q)
                if sh + 5 > bits:
                    break
                s = (int(msg) >> sh) & 31
                if s >= 24:
                    continue
                if q > 0 and sh + 5 + q <= bits:
                    b = (int(msg) >> (sh + 5)) & ((1 << q) - 1)
                    store[s] = bucket_val(b, q)
        cand = set(sig0) | set(sig1)
        top = np.lexsort((np.arange(24), -pub_sc))[:2]
        for s in top:
            cand.add(int(s))
        best_s, best_key = 0, None
        for s in cand:
            est = min(sig0.get(s, pr[s, 0]), sig1.get(s, pr[s, 1]))
            key = (est, pub_sc[s], -s)
            if best_key is None or key > best_key:
                best_key, best_s = key, s
        return int(best_s)

    def choose(row):
        row = np.asarray(row, dtype=np.int64)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        pub = row[5:125].reshape(24, 5)
        own = row[125:149].astype(np.float64)
        bits = max(0, min(32, bits))
        if phase == 0:
            if bits <= 0:
                return 0
            return int(encode(role, bits, pub, own))
        return int(decode(bits, pub, m0, m1))

    return choose
