import numpy as np

def fit(X, Y):
    # X: (4096,24,5) public features, Y: (4096,24,2) actual readiness
    N = X.shape[0]
    F = X.reshape(-1, 5).astype(np.float64)
    Fb = np.concatenate([F, np.ones((F.shape[0], 1))], axis=1)
    lam = 1.0
    A = Fb.T @ Fb + lam * np.eye(6)
    Ainv = np.linalg.inv(A)
    coefs = []
    for r in range(2):
        y = Y[:, :, r].reshape(-1).astype(np.float64)
        coefs.append(Ainv @ (Fb.T @ y))
    coefs = np.array(coefs)  # (2,6)

    def predict(pub):  # pub: (24,5) -> (24,2) clipped readiness estimates
        F1 = np.concatenate([pub.astype(np.float64),
                             np.ones((24, 1))], axis=1)
        p = F1 @ coefs.T
        return np.clip(p, 0.0, 100.0)

    def encode(bits, own):
        order = np.argsort(-own, kind='stable')
        if bits <= 0:
            return 0
        if bits >= 12:
            n = min(bits // 12, 24)
            msg = 0
            for k in range(n):
                s = int(order[k])
                v = int(np.clip(int(own[s]), 0, 100))
                msg = (msg << 12) | (s << 7) | v
            return msg
        # short message: 5-bit site + (bits-5)-bit value of own top site
        s = int(order[0])
        qb = max(bits - 5, 0)
        v = int(np.clip(int(own[s]), 0, 100))
        q = (v * ((1 << qb) - 1)) // 100 if qb else 0
        return (s << qb) | q

    def decode(bits, msg, est, pub):
        if bits <= 0:
            return
        if bits >= 12:
            n = min(bits // 12, 24)
            for k in range(n):
                sh = 12 * (n - 1 - k)
                s = (msg >> (sh + 7)) & 31
                v = msg >> sh & 127
                if 0 <= s < 24 and v <= 100:
                    est[s] = float(v)
            return
        qb = max(bits - 5, 0)
        s = (msg >> qb) & 31
        if s >= 24:
            return
        if qb:
            q = msg & ((1 << qb) - 1)
            est[s] = float(q * 100) / float((1 << qb) - 1)

    def choose(row):
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        msg0 = int(row[3]); msg1 = int(row[4])
        pub = row[5:125].reshape(24, 5).astype(np.int64)
        own = row[125:149].astype(np.int64)
        if phase == 0:
            if bits <= 0:
                return 0
            return int(encode(bits, own)) % (1 << bits)
        # phase 1: identical shared decoding for both roles
        pred = predict(pub)
        est_f = pred[:, 0].copy()
        est_a = pred[:, 1].copy()
        if bits > 0:
            decode(bits, msg0, est_f, pub)
            decode(bits, msg1, est_a, pub)
        score = np.minimum(est_f, est_a)
        return int(np.argmax(score))

    return choose
