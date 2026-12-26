import numpy as np

def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    n = X.shape[0]

    # Features per site: [1, travel_f, travel_a, work_f, work_a, road]
    F = np.concatenate([np.ones((n, 24, 1)), X], axis=2)  # (n,24,6)
    Ff = F.reshape(-1, 6)

    # Ridge regression for each role's readiness
    lam = 1.0
    A = Ff.T @ Ff + lam * np.eye(6)
    Wf = np.linalg.solve(A, Ff.T @ Y[:, :, 0].reshape(-1))
    Wa = np.linalg.solve(A, Ff.T @ Y[:, :, 1].reshape(-1))

    def band_of(r):
        b = int(np.clip(r // 13, 0, 7))
        return b

    def choose(row):
        row = np.asarray(row)
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        pub = row[5:125].reshape(24, 5).astype(np.float64)
        own = row[125:149].astype(np.float64)

        Fe = np.concatenate([np.ones((24, 1)), pub], axis=1)  # (24,6)
        pred = np.stack([Fe @ Wf, Fe @ Wa], axis=1)  # (24,2)
        pred = np.clip(pred, 0, 100)
        other = 1 - role

        # Public-prior fallback site
        pub_min = np.minimum(pred[:, 0], pred[:, 1])
        pub_site = int(np.argmax(pub_min))

        if phase == 0:
            if bits < 5:
                return 0
            vals = np.minimum(own, pred[:, other])
            s = int(np.argmax(vals))
            msg = (s << 3) | band_of(own[s])
            if msg >= (1 << bits):
                msg = (1 << bits) - 1
            return int(msg)

        # Phase 1
        my_msg = m0 if role == 0 else m1
        pt_msg = m1 if role == 0 else m0
        my_site = my_msg >> 3
        pt_site = pt_msg >> 3
        pt_band = pt_msg & 7

        cands = {pub_site}
        if my_site < 24:
            cands.add(my_site)
        if pt_site < 24:
            cands.add(pt_site)

        best_s, best_v = pub_site, -1.0
        for s in cands:
            own_v = own[s]
            if s == pt_site and bits >= 8:
                pt_v = pt_band * 13.0 + 6.0
            else:
                pt_v = pred[s, other]
            v = min(own_v, pt_v)
            if v > best_v:
                best_v, best_s = v, s
        return int(best_s)

    return choose
