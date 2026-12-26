import numpy as np

def fit(X, Y):
    N = X.shape[0]
    F = X.reshape(-1, 5).astype(np.float64)
    Fb = np.concatenate([F, np.ones((F.shape[0], 1))], axis=1)
    lam = 1.0
    Ainv = np.linalg.inv(Fb.T @ Fb + lam * np.eye(6))
    # per-role readiness regressions
    coefs = np.zeros((2, 6))
    for r in range(2):
        y = Y[:, :, r].reshape(-1).astype(np.float64)
        coefs[r] = Ainv @ (Fb.T @ y)
    # direct regression on the achieved min (what we are paid)
    ym = np.minimum(Y[:, :, 0], Y[:, :, 1]).reshape(-1).astype(np.float64)
    coef_min = Ainv @ (Fb.T @ ym)

    def models(pub):
        F1 = np.concatenate([pub.astype(np.float64),
                             np.ones((24, 1))], axis=1)
        p = np.clip(F1 @ coefs.T, 0.0, 100.0)      # (24,2) per-role estimates
        pm = np.clip(F1 @ coef_min, 0.0, 100.0)    # (24,) predicted min
        return p, pm

    def candidates(pm):
        # shared deterministic ranking of sites by predicted min
        return np.argsort(-pm, kind='stable')

    def quant(v, b):
        return int((int(np.clip(v, 0, 100)) * ((1 << b) - 1) + 50) // 100)

    def dequant(q, b):
        return q * 100.0 / float((1 << b) - 1)

    def layout(bits):
        # returns (n_explicit, extra_bits) shared by encoder/decoder
        if bits <= 0:
            return 0, 0
        if bits < 12:
            return 0, bits           # one implicit full-precision value
        n = min(bits // 12, 24)
        rem = bits - 12 * n
        return n, (8 if rem >= 8 else 0)

    def encode(bits, own, cand):
        n, eb = layout(bits)
        if n == 0 and eb == 0:
            return 0
        if n == 0:  # short message: value at shared top candidate only
            return quant(own[cand[0]], eb)
        msg = 0
        for k in range(n):
            s = int(cand[k])
            msg = (msg << 12) | (s << 7) | quant(own[s], 7)
        if eb:
            msg = (msg << 8) | quant(own[cand[n]], 8)
        return msg

    def decode(bits, msg, est, mask, cand):
        n, eb = layout(bits)
        if n == 0 and eb == 0:
            return
        if n == 0:
            q = msg & ((1 << eb) - 1)
            s = int(cand[0])
            est[s] = dequant(q, eb)
            mask[s] = True
            return
        for k in range(n):
            sh = eb + 12 * (n - 1 - k)
            s = (msg >> (sh + 7)) & 31
            q = (msg >> sh) & 127
            if 0 <= s < 24:
                est[s] = dequant(q, 7)
                mask[s] = True
        if eb:
            q = msg & 255
            s = int(cand[n])
            est[s] = dequant(q, 8)
            mask[s] = True

    def choose(row):
        bits = int(row[1]); phase = int(row[2])
        msg0 = int(row[3]); msg1 = int(row[4])
        pub = row[5:125].reshape(24, 5).astype(np.int64)
        own = row[125:149].astype(np.int64)
        if phase == 0:
            if bits <= 0:
                return 0
            _, pm = models(pub)
            return int(encode(bits, own, candidates(pm))) % (1 << bits)
        # phase 1: identical shared decoding for both roles
        pred, pm = models(pub)
        cand = candidates(pm)
        est_f = pred[:, 0].copy(); est_a = pred[:, 1].copy()
        mf = np.zeros(24, dtype=bool); ma = np.zeros(24, dtype=bool)
        if bits > 0:
            decode(bits, msg0, est_f, mf, cand)
            decode(bits, msg1, est_a, ma, cand)
        score = pm.copy()
        both = mf & ma
        score[both] = np.minimum(est_f[both], est_a[both])
        return int(np.argmax(score))

    return choose
