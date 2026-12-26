import numpy as np


def fit(X, Y):
    Xf = np.asarray(X, dtype=np.float64)
    Yf = np.asarray(Y, dtype=np.float64)
    n_boards, n_sites, _ = Xf.shape
    n_obs = n_boards * n_sites
    q_levels = np.array([0.05, 0.20, 0.50, 0.80, 0.95])
    n_q = len(q_levels)

    # Public features are the same for both roles; fit one common scaling.
    flat_pub = Xf.reshape(n_obs, 5)

    def raw_features(P):
        # P: (..., 5), ordered t0,t1,w0,w1,road according to row layout.
        z = np.asarray(P, dtype=np.float64)
        cols = [z[..., j] for j in range(5)]

        feats = []
        feats.extend(cols)
        feats.extend([c * c for c in cols])

        # All pairwise interactions.
        for a in range(5):
            for b in range(a + 1, 5):
                feats.append(cols[a] * cols[b])

        # Flexible monotone/nonlinear terms at fixed broad thresholds.
        for c in cols:
            for cut in (10.0, 20.0, 35.0, 50.0, 70.0):
                feats.append(np.maximum(c - cut, 0.0))

        t0, t1, w0, w1, road = cols
        feats.extend([
            np.abs(t0 - w0),
            np.abs(t1 - w1),
            t0 + w0,
            t1 + w1,
            t0 + w0 + t1 + w1,
            np.abs((t0 + w0) - (t1 + w1)),
            road * (t0 + w0),
            road * (t1 + w1),
            road * road * road,
        ])
        return np.stack(feats, axis=-1)

    F_all = raw_features(flat_pub).reshape(n_obs, -1)
    mu = F_all.mean(axis=0)
    sd = F_all.std(axis=0)
    sd[sd < 1e-8] = 1.0

    def design(P):
        F = raw_features(P).reshape(-1, F_all.shape[1])
        Z = (F - mu) / sd
        return np.concatenate([np.ones((Z.shape[0], 1)), Z], axis=1)

    A = design(flat_pub)
    reg = np.eye(A.shape[1]) * 0.25
    reg[0, 0] = 0.0
    AtA = A.T @ A + reg

    models = []
    pbounds = []
    tbounds = []
    cond_tables = []
    marginal_tables = []
    res_tables = []
    global_res_q = []
    global_mean = []

    for role in range(2):
        y = Yf[:, :, role].reshape(-1)
        coef = np.linalg.solve(AtA, A.T @ y)
        pred = A @ coef

        pred_bounds = np.percentile(pred, np.arange(10, 100, 10))
        tier_bounds = np.percentile(y, np.arange(12.5, 100, 12.5))
        dec = np.searchsorted(pred_bounds, pred)
        tier = np.searchsorted(tier_bounds, y)
        resid = y - pred

        sums = np.zeros((10, 8), dtype=np.float64)
        counts = np.zeros((10, 8), dtype=np.float64)
        marginal = np.zeros(10, dtype=np.float64)
        marginal_counts = np.zeros(10, dtype=np.float64)

        np.add.at(sums, (dec, tier), y)
        np.add.at(counts, (dec, tier), 1.0)
        np.add.at(marginal, dec, y)
        np.add.at(marginal_counts, dec, 1.0)

        gmean = float(y.mean())
        marginal_mean = np.where(
            marginal_counts > 0,
            marginal / np.maximum(marginal_counts, 1.0),
            gmean,
        )
        conditional_mean = np.where(
            counts > 0,
            sums / np.maximum(counts, 1.0),
            0.0,
        )
        empty = counts == 0
        conditional_mean[empty] = np.broadcast_to(
            marginal_mean[:, None], (10, 8)
        )[empty]

        rq = np.zeros((10, n_q), dtype=np.float64)
        grq = np.percentile(resid, 100.0 * q_levels)
        for d in range(10):
            vals = resid[dec == d]
            if vals.size >= 10:
                rq[d] = np.percentile(vals, 100.0 * q_levels)
            else:
                rq[d] = grq

        models.append(coef)
        pbounds.append(pred_bounds)
        tbounds.append(tier_bounds)
        cond_tables.append(conditional_mean)
        marginal_tables.append(marginal_mean)
        res_tables.append(rq)
        global_res_q.append(grq)
        global_mean.append(gmean)

    def predict_role(pub, role):
        return design(pub) @ models[role]

    def dist_unknown(role, pred):
        # Estimated readiness distribution without a private-readiness message.
        d = np.searchsorted(pbounds[role], pred)
        rq = res_tables[role][d]
        return np.clip(pred[..., None] + rq, 0.0, 100.0)

    def dist_known(role, pred_scalar, tier):
        # Use the conditional tier mean, retaining residual spread around its median.
        d = int(np.searchsorted(pbounds[role], pred_scalar))
        center = cond_tables[role][d, tier]
        rq = res_tables[role][d]
        deviations = rq - rq[n_q // 2]
        return np.clip(center + deviations, 0.0, 100.0)

    def expected_min_matrix(own_values, partner_dist):
        # own_values: (24,), partner_dist: (24, n_q)
        return np.mean(
            np.minimum(own_values[:, None], partner_dist),
            axis=1,
        )

    def expected_pair_min(d0, d1):
        return float(np.mean(np.minimum(d0[:, None], d1[None, :])))

    def public_candidate_scores(preds):
        d0 = dist_unknown(0, preds[0])
        d1 = dist_unknown(1, preds[1])
        scores = np.zeros(24, dtype=np.float64)
        for s in range(24):
            scores[s] = expected_pair_min(d0[s], d1[s])
        return scores

    def choose(row):
        row = np.asarray(row, dtype=np.int64)
        role = int(row[0])
        bits = int(row[1])
        phase = int(row[2])
        msg0 = int(row[3])
        msg1 = int(row[4])
        pub = row[5:125].reshape(24, 5).astype(np.float64)
        own = row[125:149].astype(np.float64)

        if phase == 0:
            if bits <= 0:
                return 0

            partner_pred = predict_role(pub, 1 - role)
            partner_dist = dist_unknown(1 - role, partner_pred)
            scores = expected_min_matrix(own, partner_dist)

            # Deterministic argmax: NumPy selects the lowest-index maximum.
            site = int(np.argmax(scores))
            tier = int(np.searchsorted(tbounds[role], own[site]))
            tier = min(7, max(0, tier))
            msg = 32 * tier + site

            if bits < 30:
                cap = 1 << bits
            else:
                cap = 1 << 30
            return int(msg % cap)

        preds = [predict_role(pub, 0), predict_role(pub, 1)]
        public_scores = public_candidate_scores(preds)

        if bits <= 0:
            # At silence, both zeros are placeholders, not messages.
            return int(np.argmax(public_scores))

        candidates = []
        seen = set()
        tiers = [{}, {}]

        # Well-formed protocol messages are 32*tier + site.  Preserve first
        # proposal order for deterministic tie-breaking.
        for r, msg in enumerate((msg0, msg1)):
            site = msg % 32
            tier = msg // 32
            valid = 0 <= site < 24 and 0 <= tier <= 7
            if valid:
                tiers[r][site] = tier
                if site not in seen:
                    seen.add(site)
                    candidates.append(site)

        # Add the strongest public-only candidates as robust fallbacks.
        for site in np.argsort(-public_scores, kind="stable")[:4]:
            s = int(site)
            if s not in seen:
                seen.add(s)
                candidates.append(s)

        if not candidates:
            return int(np.argmax(public_scores))

        best_site = candidates[0]
        best_score = -1.0e100

        for site in candidates:
            dists = []
            for r in range(2):
                if site in tiers[r]:
                    dists.append(
                        dist_known(r, float(preds[r][site]), tiers[r][site])
                    )
                else:
                    d = int(np.searchsorted(pbounds[r], preds[r][site]))
                    dists.append(
                        np.clip(
                            preds[r][site] + res_tables[r][d],
                            0.0,
                            100.0,
                        )
                    )

            score = expected_pair_min(dists[0], dists[1])
            if score > best_score + 1e-10:
                best_score = score
                best_site = site

        return int(best_site)

    return choose
