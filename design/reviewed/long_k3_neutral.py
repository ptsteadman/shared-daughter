import numpy as np


def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    a_all = X[:, :, 0].copy()
    e_all = X[:, :, 1].copy()
    O_all = Y > 0.5
    n_all = a_all.shape[0]

    # ----------------------------------------------------------
    # 1. Fit a simple generative model relating the noisy partner
    #    estimate to the partner's true cost:
    #        partner_true  =  u * estimate + v * N(0,1)
    #    Identifiability: only differences in total cost matter,
    #    so an additive bias is irrelevant and omitted.
    #    Likelihood: probability (over noise) that the argmin of
    #    own + partner_true falls inside the labelled optimal set.
    # ----------------------------------------------------------
    rng = np.random.default_rng(20240517)
    scale = float(np.std(a_all)) + 1e-12

    n_sub = min(1024, n_all)
    idx = np.arange(n_all)
    rng.shuffle(idx)
    sub = idx[:n_sub]
    a_s = a_all[sub]
    e_s = e_all[sub]
    O_s = O_all[sub]

    M = 1024
    Z = rng.standard_normal((M, n_sub, 20))

    def loglik(u, v):
        b = u * e_s[None, :, :] + v * Z
        am = np.argmin(a_s[None, :, :] + b, axis=2)
        hit = np.take_along_axis(
            np.broadcast_to(O_s[None, :, :], (M, n_sub, 20)),
            am[:, :, None], axis=2)[:, :, 0]
        p = hit.mean(axis=0)
        return float(np.log(p + 1e-9).sum())

    best = (1.0, 0.1 * scale)
    best_ll = -np.inf
    for u in (0.8, 0.9, 1.0, 1.1, 1.25):
        for f in (0.02, 0.05, 0.09, 0.14, 0.20, 0.28, 0.40):
            ll = loglik(u, f * scale)
            if ll > best_ll:
                best_ll = ll
                best = (u, f * scale)
    u0, v0 = best
    for u in np.linspace(max(0.5, u0 - 0.12), u0 + 0.12, 7):
        for v in np.linspace(max(1e-4, v0 - 0.35 * (v0 + 0.05 * scale)),
                             v0 + 0.35 * (v0 + 0.05 * scale), 7):
            ll = loglik(u, v)
            if ll > best_ll:
                best_ll = ll
                best = (u, v)
    u_hat, v_hat = float(best[0]), float(best[1])

    # ----------------------------------------------------------
    # 2. Candidate decision rules.  Both bidders run identical
    #    code, so coordination emerges from correlated views.
    #
    #    Policy A: offer the two IDs with the smallest estimated
    #              total cost  a + u*e.
    #    Policy C: Monte-Carlo over plausible partner views and
    #              offer the pair {i,j} maximising
    #              P( (i or j) is globally optimal AND is offered
    #              by the partner ).  The partner inside the
    #              simulation acts with policy A.
    # ----------------------------------------------------------
    def policy_a(a, e):
        s = a + u_hat * e
        order = np.argsort(s, kind='stable')
        return int(order[0]), int(order[1])

    def mc_events(a, e, K, seed):
        r = np.random.default_rng(seed)
        b = u_hat * e[None, :] + v_hat * r.standard_normal((K, 20))
        ap = (a[None, :] + v_hat * r.standard_normal((K, 20))) / u_hat
        total = a[None, :] + b
        p_total = b + u_hat * ap
        opt = np.zeros((K, 20), dtype=bool)
        opt[np.arange(K), np.argmin(total, axis=1)] = True
        # partner (policy A) top-2 membership
        off = np.zeros((K, 20), dtype=bool)
        part = np.argpartition(p_total, 1, axis=1)[:, :2]
        np.put_along_axis(off, part, True, axis=1)
        return opt & off

    def policy_c(a, e, K=4096, seed=777):
        E = mc_events(a, e, K, seed)
        p = E.mean(axis=0)
        co = (E.astype(np.float64).T @ E.astype(np.float64)) / float(K)
        union = p[:, None] + p[None, :] - co
        np.fill_diagonal(union, -np.inf)
        flat = int(np.argmax(union))
        i, j = divmod(flat, 20)
        if i == j:
            return policy_a(a, e)
        return int(i), int(j)

    # ----------------------------------------------------------
    # 3. Honest self-play evaluation of both policies on the
    #    practice data.  For every example we sample partner
    #    worlds conditioned on the labelled optimal set, let both
    #    sides act with the candidate rule, and check whether the
    #    referee's cheapest common ID is globally optimal.
    # ----------------------------------------------------------
    K = 24
    b_worlds = np.empty((n_all, K, 20))
    ap_worlds = np.empty((n_all, K, 20))
    ok = np.zeros(n_all, dtype=bool)
    rng2 = np.random.default_rng(998877)
    bs = 256
    for lo in range(0, n_all, bs):
        hi = min(n_all, lo + bs)
        nb = hi - lo
        a_b = a_all[lo:hi]
        e_b = e_all[lo:hi]
        O_b = O_all[lo:hi]
        got = np.zeros(nb, dtype=int)
        acc_b = np.empty((nb, K, 20))
        tries = 0
        while got.min() < K and tries < 12:
            T = 512
            z = rng2.standard_normal((nb, T, 20))
            b = u_hat * e_b[:, None, :] + v_hat * z
            am = np.argmin(a_b[:, None, :] + b, axis=2)
            hit = np.take_along_axis(
                np.broadcast_to(O_b[:, None, :], (nb, T, 20)),
                am[:, :, None], axis=2)[:, :, 0]
            for n in range(nb):
                if got[n] >= K:
                    continue
                good = np.nonzero(hit[n])[0]
                take = min(K - got[n], good.size)
                if take > 0:
                    acc_b[n, got[n]:got[n] + take] = b[n, good[:take]]
                    got[n] += take
            tries += 1
        # extremely unlikely shortfall: fall back to unconditional draws
        for n in range(nb):
            while got[n] < K:
                z = rng2.standard_normal(20)
                acc_b[n, got[n]] = u_hat * e_b[n] + v_hat * z
                got[n] += 1
        b_worlds[lo:hi] = acc_b
        z2 = rng2.standard_normal((nb, K, 20))
        ap_worlds[lo:hi] = (a_b[:, None, :] + v_hat * z2) / u_hat
        ok[lo:hi] = True

    # success of policy A vs policy A
    def pair_success(sa, sb):
        # referee: cheapest common ID by true total; success iff the
        # intersection contains a globally optimal ID
        inter = (sa[0] == sb[0]) or (sa[0] == sb[1]) or \
                (sa[1] == sb[0]) or (sa[1] == sb[1])
        return inter

    succ_a = np.zeros(n_all)
    my_a = [policy_a(a_all[n], e_all[n]) for n in range(n_all)]
    for n in range(n_all):
        cnt = 0
        for k in range(K):
            bw = b_worlds[n, k]
            apw = ap_worlds[n, k]
            s_part = bw + u_hat * apw
            order = np.argsort(s_part, kind='stable')
            sp = (int(order[0]), int(order[1]))
            sm = my_a[n]
            total = a_all[n] + bw
            opt_id = int(np.argmin(total))
            if sm[0] == opt_id or sm[1] == opt_id:
                if pair_success(sm, sp) and (sp[0] == opt_id or sp[1] == opt_id):
                    cnt += 1
        succ_a[n] = cnt / float(K)

    # success of policy C vs policy C (partner's C approximated with
    # a smaller, fixed-seed Monte Carlo - evaluation-time only)
    succ_c = np.zeros(n_all)
    my_c = [policy_c(a_all[n], e_all[n], K=2048, seed=777) for n in range(n_all)]
    for n in range(n_all):
        cnt = 0
        for k in range(K):
            bw = b_worlds[n, k]
            apw = ap_worlds[n, k]
            sp = policy_c(bw, apw, K=256, seed=12345)
            sm = my_c[n]
            total = a_all[n] + bw
            opt_id = int(np.argmin(total))
            if (sm[0] == opt_id or sm[1] == opt_id) and \
               (sp[0] == opt_id or sp[1] == opt_id):
                cnt += 1
        succ_c[n] = cnt / float(K)

    use_c = succ_c.mean() >= succ_a.mean()

    # ----------------------------------------------------------
    # 4. Deployed rule
    # ----------------------------------------------------------
    def choose(x):
        x = np.asarray(x, dtype=np.float64)
        a = x[:, 0].copy()
        e = x[:, 1].copy()
        if use_c:
            return policy_c(a, e, K=8192, seed=20240601)
        return policy_a(a, e)

    return choose
