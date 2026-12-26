import numpy as np


def fit(X, Y):
    X = np.asarray(X); Y = np.asarray(Y)
    nB = X.shape[0]
    road = X[:, :, 4].astype(np.float64).ravel()

    def design(col_t, col_w):
        t = X[:, :, col_t].astype(np.float64).ravel()
        w = X[:, :, col_w].astype(np.float64).ravel()
        ones = np.ones_like(t)
        return np.stack([ones, t, w, road, t * road, w * road], axis=1)

    coefs = []
    for r in range(2):
        A = design(r, 2 + r)                       # (nB*24, 6)
        y = Y[:, :, r].astype(np.float64).ravel()
        G = A.T @ A + 1e-3 * np.eye(A.shape[1])
        c = np.linalg.solve(G, A.T @ y)
        coefs.append(c)

    def predict(pub):                            # pub (24,5) -> (24,2) preds
        rd = pub[:, 4].astype(np.float64)
        out = np.empty((24, 2))
        for r in range(2):
            t = pub[:, r].astype(np.float64)
            w = pub[:, 2 + r].astype(np.float64)
            A = np.stack([np.ones(24), t, w, rd, t * rd, w * rd], axis=1)
            out[:, r] = np.clip(A @ coefs[r], 0.0, 100.0)
        return out

    def layout(bits):
        if bits < 5:
            return 0, 0
        n = 1 + (1 if bits >= 16 else 0) + (1 if bits >= 26 else 0)
        q = (bits - 5 * n) // n
        q = int(max(0, min(8, q)))
        while n > 1 and (5 + q) * n > bits:
            n -= 1
            q = int(max(0, min(8, (bits - 5 * n) // n)))
        return n, q

    def bucket_of(val, q):
        if q <= 0:
            return 0
        lev = (1 << q) - 1
        return int(np.clip(int(round(float(val) * lev / 100.0)), 0, lev))

    def bucket_val(b, q):
        lev = (1 << q) - 1
        return (b + 0.5) * 100.0 / lev

    def encode(role, bits, pub, own):
        n, q = layout(bits)
        if n == 0:
            return 0
        pr = predict(pub)
        other = pr[:, 1 - role]
        sc = np.minimum(own.astype(np.float64), other)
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
        return int(msg) & ((1 << bits) - 1 if bits > 0 else 0)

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
        cand.add(int(np.argmax(pub_sc)))
        best_s, best_key = 0, None
        for s in cand:
            v0 = sig0.get(s, pr[s, 0])
            v1 = sig1.get(s, pr[s, 1])
            est = min(v0, v1)
            key = (est, pub_sc[s], -s)          # tie: higher pub score, lower idx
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
