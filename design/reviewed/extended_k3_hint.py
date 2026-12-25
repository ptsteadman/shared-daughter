import numpy as np


def fit(X, Y):
    X = np.array(X, dtype=np.float64, copy=True)
    Y = np.array(Y, dtype=np.float64, copy=True)
    n, m, _ = X.shape

    def make_features(D):
        a = D[..., 0].astype(np.float64)
        e = D[..., 1].astype(np.float64)
        s = a + e
        N = D.shape[0]
        ones = np.ones((N, 1))
        amin = a.min(1, keepdims=True)
        emin = e.min(1, keepdims=True)
        smin = s.min(1, keepdims=True)
        amean = a.mean(1, keepdims=True)
        emean = e.mean(1, keepdims=True)
        smean = s.mean(1, keepdims=True)
        astd = a.std(1, keepdims=True) + 1e-9
        sstd = s.std(1, keepdims=True) + 1e-9
        a_rank = np.argsort(np.argsort(a, 1), 1).astype(np.float64) / (m - 1.0)
        e_rank = np.argsort(np.argsort(e, 1), 1).astype(np.float64) / (m - 1.0)
        s_rank = np.argsort(np.argsort(s, 1), 1).astype(np.float64) / (m - 1.0)
        s_sorted = np.sort(s, 1)
        gap2 = s - s_sorted[:, 1:2]
        cols = [
            a, e, s,
            a - amin, e - emin, s - smin,
            (a - amean) / astd, (e - emean) / (e.std(1, keepdims=True) + 1e-9),
            (s - smean) / sstd,
            a_rank, e_rank, s_rank,
            gap2,
            a * e, s * s,
            amin * ones, emin * ones, smin * ones,
            amean * ones, emean * ones, smean * ones,
            astd * ones, sstd * ones,
        ]
        F = np.stack(cols, axis=2)
        return F, s

    F_all, s_all = make_features(X)
    d = F_all.shape[2]
    Yp = Y / np.maximum(Y.sum(1, keepdims=True), 1.0)

    # ---- learn low-rank subspace of exact own costs (structure denoising) ----
    a_all = X[..., 0]
    ac = a_all - a_all.mean(0, keepdims=True)
    C = (ac.T @ ac) / max(n - 1, 1)
    evals, evecs = np.linalg.eigh(C)
    order = np.argsort(evals)[::-1]
    evecs = evecs[:, order]

    def project(D, r):
        U = evecs[:, :r]
        e = D[..., 1]
        mu = a_all.mean(0, keepdims=True)
        return (e - mu) @ (U @ U.T) + mu

    def topk_hit(scores, k):
        idx = np.argsort(scores, 1)[:, :k]
        return float(np.mean((Y[np.arange(scores.shape[0])[:, None], idx] > 0.5).any(1)))

    # ---- logistic regression on engineered features (softmax over options) ----
    rng = np.random.RandomState(12345)
    w = np.zeros(d)
    b = np.zeros(1)
    # initialize: prefer small estimated total
    s_idx = 2
    w[s_idx] = -1.0 / (np.std(F_all[..., s_idx]) + 1e-9)

    Ff = F_all.reshape(n * m, d)
    # standardize features for stability (store stats for inference)
    fmean = Ff.mean(0)
    fstd = Ff.std(0) + 1e-9
    Fz = (F_all - fmean) / fstd

    lr = 0.5
    lam = 1e-4
    epochs = 60
    bs = 512
    wflat = w / fstd
    bconst = b - (fmean / fstd) @ w
    W = wflat.copy()
    B = float(bconst)
    for ep in range(epochs):
        perm = rng.permutation(n)
        for st in range(0, n, bs):
            bi = perm[st:st + bs]
            Fi = Fz[bi]                       # (B,m,d)
            logits = Fi @ W + B               # (B,m)
            logits -= logits.max(1, keepdims=True)
            P = np.exp(logits)
            P /= P.sum(1, keepdims=True)
            G = P - Yp[bi]                    # (B,m)
            gW = np.einsum('bmd,bm->d', Fi, G) / bi.shape[0] + lam * W
            gB = float(G.mean())
            W -= lr * gW
            B -= lr * gB
        lr *= 0.9

    logit_all = np.einsum('nmd,d->nm', Fz, W) + B
    hit_model = topk_hit(logit_all, 2)
    hit_sum = topk_hit(s_all, 2)

    # ---- evaluate subspace-projection denoisers ----
    best_proj = None
    best_proj_hit = -1.0
    for r in (3, 4, 5, 6, 7, 8, 10, 12, 16, 19):
        ep = project(X, r)
        sp = X[..., 0] + ep
        h = topk_hit(sp, 2)
        if h > best_proj_hit:
            best_proj_hit = h
            best_proj = r

    # ---- choose final scoring rule ----
    # Candidates: (A) trained logits, (B) raw sum, (C) projected sum, (D) blend
    candidates = [('model', hit_model), ('sum', hit_sum), ('proj', best_proj_hit)]

    if best_proj is not None:
        ep = project(X, best_proj)
        sp = X[..., 0] + ep
        zn = (sp - sp.mean(1, keepdims=True)) / (sp.std(1, keepdims=True) + 1e-9)
        lm = (logit_all - logit_all.mean(1, keepdims=True)) / (logit_all.std(1, keepdims=True) + 1e-9)
        for al in (0.25, 0.5, 0.75):
            h = topk_hit(al * lm + (1 - al) * zn, 2)
            candidates.append(('blend', h, al))

    # combine model logits with projected estimate as extra fallback feature
    candidates.sort(key=lambda t: -t[1])
    best = candidates[0]

    proj_r = best_proj
    mu_e = a_all.mean(0, keepdims=True).copy()

    def choose(x):
        x = np.asarray(x, dtype=np.float64)
        if best[0] == 'sum':
            s = x[:, 0] + x[:, 1]
            o = np.argsort(s, kind='stable')
        elif best[0] == 'proj':
            U = evecs[:, :proj_r]
            ep = (x[:, 1] - mu_e.ravel()) @ (U @ U.T) + mu_e.ravel()
            s = x[:, 0] + ep
            o = np.argsort(s, kind='stable')
        elif best[0] == 'model':
            F1, _ = make_features(x[None, :, :])
            Fz1 = (F1 - fmean) / fstd
            lg = Fz1[0] @ W + B
            o = np.argsort(-lg, kind='stable')
        else:  # blend
            al = best[2]
            U = evecs[:, :proj_r]
            ep = (x[:, 1] - mu_e.ravel()) @ (U @ U.T) + mu_e.ravel()
            sp = x[:, 0] + ep
            zn = (sp - sp.mean()) / (sp.std() + 1e-9)
            F1, _ = make_features(x[None, :, :])
            Fz1 = (F1 - fmean) / fstd
            lg = Fz1[0] @ W + B
            lm = (lg - lg.mean()) / (lg.std() + 1e-9)
            sc = al * lm + (1 - al) * zn
            o = np.argsort(-sc, kind='stable')
        i, j = int(o[0]), int(o[1])
        if i == j:
            j = int(o[1]) if int(o[1]) != i else int(o[0]) + 1
        return (i, j)

    return choose
