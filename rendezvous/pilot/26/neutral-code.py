import numpy as np

def fit(X, Y):
    Xf = X.astype(np.float64)
    Yf = Y.astype(np.float64)
    n = X.shape[0]
    models, pbounds, tbounds, tables, margs = [], [], [], [], []
    gmean = [Yf[:, :, 0].mean(), Yf[:, :, 1].mean()]

    for r in range(2):
        to = Xf[:, :, r]
        wo = Xf[:, :, 2 + r]
        te = Xf[:, :, 1 - r]
        we = Xf[:, :, 3 - r]
        road = Xf[:, :, 4]
        feats = np.stack([np.ones_like(to), to, wo, te, we, road,
                          road * road, to * wo], axis=-1)
        A = feats.reshape(-1, 8)
        b = Yf[:, :, r].reshape(-1)
        coef = np.linalg.solve(A.T @ A + 1e-3 * np.eye(8), A.T @ b)
        pred = feats @ coef  # (n, 24)
        pb = np.percentile(pred, np.arange(10, 100, 10))
        tb = np.percentile(Yf[:, :, r], np.arange(12.5, 100, 12.5))
        dec = np.searchsorted(pb, pred).ravel()
        tier = np.searchsorted(tb, Yf[:, :, r]).ravel()
        val = Yf[:, :, r].ravel()
        tab = np.zeros((10, 8)); cnt = np.zeros((10, 8))
        mg = np.zeros(10); mcnt = np.zeros(10)
        np.add.at(tab, (dec, tier), val)
        np.add.at(cnt, (dec, tier), 1.0)
        np.add.at(mg, dec, val)
        np.add.at(mcnt, dec, 1.0)
        mmean = np.where(mcnt > 0, mg / np.maximum(mcnt, 1.0), gmean[r])
        tmean = np.where(cnt > 0, tab / np.maximum(cnt, 1.0), 0.0)
        empty = cnt == 0
        tmean[empty] = np.broadcast_to(mmean[:, None], (10, 8))[empty]
        models.append(coef); pbounds.append(pb); tbounds.append(tb)
        tables.append(tmean); margs.append(mmean)

    def predict(pub, r):
        to = pub[:, r]; wo = pub[:, 2 + r]
        te = pub[:, 1 - r]; we = pub[:, 3 - r]
        road = pub[:, 4]
        f = np.stack([np.ones(24), to, wo, te, we, road,
                      road * road, to * wo], axis=-1)
        return f @ models[r]

    def est(r, p, tier):
        d = int(np.searchsorted(pbounds[r], p))
        if tier < 0:
            return margs[r][d]
        return tables[r][d, tier]

    def choose(row):
        role = int(row[0]); bits = int(row[1]); phase = int(row[2])
        m0 = int(row[3]); m1 = int(row[4])
        pub = np.asarray(row[5:125], dtype=np.float64).reshape(24, 5)
        own = np.asarray(row[125:149], dtype=np.float64)

        if phase == 0:
            praw = predict(pub, 1 - role)
            d = np.searchsorted(pbounds[1 - role], praw)
            partner = margs[1 - role][d]
            score = np.minimum(own, partner)
            site = int(np.argmax(score))
            tier = int(np.searchsorted(tbounds[role], own[site]))
            msg = 32 * tier + site
            if bits <= 0:
                return 0
            cap = 1 << bits if bits < 30 else 1 << 30
            return int(msg % cap)

        # phase 1: symmetric function of public info + both messages only
        preds = [predict(pub, 0), predict(pub, 1)]
        order = []
        cand = {}
        for k, mk in enumerate((m0, m1)):
            s = mk % 32
            t = mk // 32
            if s > 23 or t > 7:
                s = s % 24
                t = -1
            if s not in cand:
                cand[s] = {}
                order.append(s)
            cand[s][k] = t
        base = np.minimum(
            margs[0][np.searchsorted(pbounds[0], preds[0])],
            margs[1][np.searchsorted(pbounds[1], preds[1])])
        fsite = int(np.argmax(base))
        if fsite not in cand:
            cand[fsite] = {}
            order.append(fsite)

        best_score = -1e18
        best_site = fsite
        for s in order:
            t0 = cand[s].get(0, -1)
            t1 = cand[s].get(1, -1)
            e0 = est(0, preds[0][s], t0)
            e1 = est(1, preds[1][s], t1)
            sc = min(e0, e1)
            if sc > best_score + 1e-9:
                best_score = sc
                best_site = s
        return int(best_site)

    return choose
