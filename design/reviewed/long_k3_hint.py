import numpy as np


def fit(X, Y):
    X = np.asarray(X, dtype=np.float64)
    Y = np.asarray(Y, dtype=np.float64)
    if X.ndim != 3 or X.shape[1] != 20 or X.shape[2] != 2:
        raise ValueError("X must have shape (n,20,2)")
    if Y.shape != (X.shape[0], 20):
        raise ValueError("Y must have shape (n,20)")
    n, d, _ = X.shape
    rng = np.random.default_rng(20240501)

    def build(A):
        A = np.asarray(A, dtype=np.float64)
        c = A[..., 0]
        e = A[..., 1]
        t = c + e
        diff = c - e
        prod = c * e
        cols = [c, e, t, diff, prod, c * c, e * e, t * t]
        for v in (c, e, t):
            mu = v.mean(axis=1, keepdims=True)
            sd = v.std(axis=1, keepdims=True)
            z = (v - mu) / (sd + 1e-8)
            order = np.argsort(v, axis=1, kind="mergesort")
            rank = np.empty_like(order)
            rr = np.arange(v.shape[1], dtype=np.float64)[None, :]
            np.put_along_axis(rank, order, rr / max(1, v.shape[1] - 1), axis=1)
            mn = v.min(axis=1, keepdims=True)
            part = np.partition(v, 1, axis=1)
            second = part[:, [1]]
            gap = v - mn
            gap2 = v - second
            cols.extend([z, rank, gap, gap2, (v <= mn + 1e-12).astype(np.float64), (v <= second + 1e-12).astype(np.float64)])
        scale = t.std(axis=1, keepdims=True) + 1e-8
        base = -(t - t.min(axis=1, keepdims=True))
        for temp in (0.03, 0.07, 0.15, 0.35, 0.8, 1.6):
            logits = base / (temp * scale)
            logits = logits - logits.max(axis=1, keepdims=True)
            ex = np.exp(logits)
            cols.append(ex / ex.sum(axis=1, keepdims=True))
        # Fixed reverse index is the complement for lexicographic triples of six jobs;
        # if the generator does not use that convention these are harmless fixed features.
        cols.extend([c[:, ::-1], e[:, ::-1], t[:, ::-1]])
        eye = np.broadcast_to(np.eye(d, dtype=np.float64), (A.shape[0], d, d))
        cols.append(eye)
        F = np.stack(cols, axis=2)
        return F.astype(np.float32, copy=False)

    F = build(X)
    p = F.shape[2]
    fmean = F.mean(axis=(0, 1), keepdims=True)
    fstd = F.std(axis=(0, 1), keepdims=True) + 1e-6
    F = (F - fmean) / fstd

    ysum = Y.sum(axis=1, keepdims=True)
    ysum[ysum <= 0] = 1.0
    Q = (Y / ysum).astype(np.float32)

    # Deterministic validation split.
    perm = rng.permutation(n)
    nval = max(256, n // 8) if n >= 1024 else max(1, n // 5)
    val = perm[:nval]
    tr = perm[nval:]
    Ftr, Fval = F[tr], F[val]
    Qtr, Qval = Q[tr], Q[val]

    h = 128
    W1 = (rng.standard_normal((p, h), dtype=np.float32) * np.sqrt(2.0 / p)).astype(np.float32)
    b1 = np.zeros((h,), dtype=np.float32)
    W2 = (rng.standard_normal((h, 1), dtype=np.float32) * np.sqrt(2.0 / h)).astype(np.float32)
    b2 = np.zeros((1,), dtype=np.float32)

    mw1 = np.zeros_like(W1); vw1 = np.zeros_like(W1)
    mb1 = np.zeros_like(b1); vb1 = np.zeros_like(b1)
    mw2 = np.zeros_like(W2); vw2 = np.zeros_like(W2)
    mb2 = np.zeros_like(b2); vb2 = np.zeros_like(b2)
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    wd = 2e-5
    lr = 1.5e-3
    epochs = 2200
    best = (-1.0, W1.copy(), b1.copy(), W2.copy(), b2.copy())

    flat_tr = Ftr.reshape(-1, p)
    qtr = Qtr
    flat_val = Fval.reshape(-1, p)
    m = flat_tr.shape[0]

    def forward_flat(flat, w1, bb1, w2, bb2):
        z1 = flat @ w1 + bb1
        a1 = np.maximum(z1, 0.0)
        logits = (a1 @ w2 + bb2).reshape(-1, d)
        return z1, a1, logits

    for it in range(1, epochs + 1):
        z1, a1, logits = forward_flat(flat_tr, W1, b1, W2, b2)
        logits = logits - logits.max(axis=1, keepdims=True)
        ex = np.exp(logits)
        prob = ex / ex.sum(axis=1, keepdims=True)
        # Soft cross entropy; averaged per example.
        dlog = (prob - qtr) / m
        da1 = (dlog.reshape(-1, d) @ W2.T)
        dz1 = da1 * (z1 > 0)
        gW2 = a1.T @ dlog.reshape(-1, d) + wd * W2
        gb2 = dlog.reshape(-1, d).sum(axis=0, keepdims=True).T
        gW1 = flat_tr.T @ dz1 + wd * W1
        gb1 = dz1.sum(axis=0)

        for g, m_, v_ in ((gW1, mw1, vw1), (gb1, mb1, vb1), (gW2, mw2, vw2), (gb2, mb2, vb2)):
            m_ *= beta1; m_ += (1 - beta1) * g
            v_ *= beta2; v_ += (1 - beta2) * (g * g)
        mh1 = mw1 / (1 - beta1 ** it); vh1 = vw1 / (1 - beta2 ** it)
        mh2 = mb1 / (1 - beta1 ** it); vh2 = vb1 / (1 - beta2 ** it)
        mh3 = mw2 / (1 - beta1 ** it); vh3 = vw2 / (1 - beta2 ** it)
        mh4 = mb2 / (1 - beta1 ** it); vh4 = vb2 / (1 - beta2 ** it)
        step = lr / (1 + it / 1800.0)
        W1 -= step * mh1 / (np.sqrt(vh1) + eps)
        b1 -= step * mh2 / (np.sqrt(vh2) + eps)
        W2 -= step * mh3 / (np.sqrt(vh3) + eps)
        b2 -= step * mh4 / (np.sqrt(vh4) + eps)

        if it % 100 == 0 or it == epochs:
            _, _, lv = forward_flat(flat_val, W1, b1, W2, b2)
            top2 = np.argpartition(lv, -2, axis=1)[:, -2:]
            hit = np.take_along_axis(Y[val], top2, axis=1).max(axis=1).mean()
            if hit > best[0]:
                best = (hit, W1.copy(), b1.copy(), W2.copy(), b2.copy())

    _, W1, b1, W2, b2 = best
    params = (W1, b1, W2, b2, fmean, fstd)

    def choose(x):
        arr = np.asarray(x, dtype=np.float64)
        if arr.shape != (20, 2):
            raise ValueError("x must have shape (20,2)")
        W1, b1, W2, b2, fmean, fstd = params
        f = build(arr[None, :, :])
        f = (f - fmean) / fstd
        flat = f.reshape(-1, f.shape[2])
        z1 = flat @ W1 + b1
        a1 = np.maximum(z1, 0.0)
        logits = (a1 @ W2 + b2).reshape(20)
        # Prefer higher score; deterministic index tie-break for coordination.
        idx = np.argpartition(logits, -2)[-2:]
        if logits[idx[0]] < logits[idx[1]]:
            idx = idx[::-1]
        elif logits[idx[0]] == logits[idx[1]] and idx[0] > idx[1]:
            idx = idx[::-1]
        return int(idx[0]), int(idx[1])

    return choose
