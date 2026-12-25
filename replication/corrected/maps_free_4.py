import numpy as np

def fit(X, Y):
    X = np.asarray(X)
    Y = np.asarray(Y, dtype=np.int64)
    maxid = int(max(1, X[:, :, [0, 2]].max()))
    nid = maxid + 2
    F = 2 * nid + 8

    def phi(e):
        z = np.zeros(F, dtype=np.float32)
        if e[0] >= 0:
            a, d, b = int(e[0]), int(e[1]), int(e[2])
            z[a + 1] = z[nid + b + 1] = 1.0
            z[2 * nid + d] = 1.0
            z[-4:] = (1.0, a / 8.0, b / 8.0, d / 3.0)
        return z

    def encode(x):
        valid = x[:, 0] >= 0
        order = np.lexsort((x[:, 2], x[:, 1], x[:, 0]))
        edges = x[order[valid[order]]]
        p = np.vstack([phi(e) for e in edges] +
                      [np.zeros(F, dtype=np.float32)] * (3 - len(edges)))
        flat = p.reshape(-1)
        rows = [np.concatenate([p[j], flat]) for j in range(3)]
        mask = np.zeros(3, dtype=np.float32)
        mask[:len(edges)] = 1.0
        return np.array(rows, dtype=np.float32), mask

    def batches(v):
        feats, masks = [], []
        for q in v:
            f, m = encode(q)
            feats.append(f)
            masks.append(m)
        return np.stack(feats).reshape(-1, 4 * F), np.stack(masks).reshape(-1)

    rng = np.random.default_rng(731942)
    n = len(X)
    perm = rng.permutation(n)
    cut = max(1, int(.88 * n))
    tr, va = perm[:cut], perm[cut:] if cut < n else perm[:1]
    A, am = batches(X[tr])
    t = np.eye(3, dtype=np.float32)[Y[tr]].reshape(-1)
    V, vm = batches(X[va])
    vy = Y[va]

    dims = (A.shape[1], 128, 64, 1)
    W, b = [], []
    for i in range(1, len(dims)):
        W.append(rng.normal(0, (2.0 / dims[i - 1]) ** .5,
                            (dims[i - 1], dims[i])).astype(np.float32))
        b.append(np.zeros((1, dims[i]), dtype=np.float32))
    mw = [np.zeros_like(w) for w in W]
    vw = [np.zeros_like(w) for w in W]
    mb = [np.zeros_like(q) for q in b]
    vb = [np.zeros_like(q) for q in b]

    def forward(Z):
        h1 = np.maximum(0, Z @ W[0] + b[0])
        h2 = np.maximum(0, h1 @ W[1] + b[1])
        return h1, h2, h2 @ W[2] + b[2]

    def accuracy():
        p = forward(V)[2].reshape(len(va), 3)
        p = np.where(vm.reshape(len(va), 3) > 0, p, -1e9)
        return (p.argmax(1) == vy).mean()

    best, bestpar, step = -1.0, None, 0
    for epoch in range(180):
        q = rng.permutation(len(A))
        for s in range(0, len(q), 2048):
            ids = q[s:s + 2048]
            z, yy = A[ids], t[ids]
            mk = am[ids].reshape(-1, 1)
            h1, h2, out = forward(z)
            g = (1.0 / (1.0 + np.exp(-np.clip(out, -30, 30))) - yy.reshape(-1, 1)) * mk / len(ids)
            grads_w = [None] * 3
            grads_b = [None] * 3
            grads_w[2], grads_b[2] = h2.T @ g, g.sum(0, keepdims=True)
            g = (g @ W[2].T) * (h2 > 0)
            grads_w[1], grads_b[1] = h1.T @ g, g.sum(0, keepdims=True)
            g = (g @ W[1].T) * (h1 > 0)
            grads_w[0], grads_b[0] = z.T @ g, g.sum(0, keepdims=True)
            step += 1
            for i in range(3):
                mw[i] = .9 * mw[i] + .1 * grads_w[i]
                vw[i] = .999 * vw[i] + .001 * grads_w[i] ** 2
                mb[i] = .9 * mb[i] + .1 * grads_b[i]
                vb[i] = .999 * vb[i] + .001 * grads_b[i] ** 2
                c1 = 1 - .9 ** step
                c2 = 1 - .999 ** step
                W[i] -= .0015 * (mw[i] / c1) / (np.sqrt(vw[i] / c2) + 1e-8)
                b[i] -= .0015 * (mb[i] / c1) / (np.sqrt(vb[i] / c2) + 1e-8)
        if (epoch + 1) % 5 == 0:
            acc = accuracy()
            if acc > best:
                best = acc
                bestpar = ([w.copy() for w in W], [q.copy() for q in b])
    if bestpar is not None:
        W, b = bestpar

    def choose(x):
        p, m = encode(np.asarray(x))
        h = np.maximum(0, p @ W[0] + b[0])
        h = np.maximum(0, h @ W[1] + b[1])
        s = (h @ W[2] + b[2]).reshape(-1)
        s = np.where(m > 0, s, -1e9)
        return int(s.argmax())

    return choose
