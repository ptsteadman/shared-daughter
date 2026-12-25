import numpy as np

def fit(X, Y):
    rng = np.random.default_rng(12345)
    X = np.asarray(X, dtype=np.float64).copy()
    Y = np.asarray(Y, dtype=np.float64).copy()
    n, k, _ = X.shape

    def features(x):
        a = x[:, :, 0]
        b = x[:, :, 1]
        s = a + b
        amin = a.min(1, keepdims=True)
        bmin = b.min(1, keepdims=True)
        smin = s.min(1, keepdims=True)
        apart = np.partition(a, 1, 1)[:, [1]]
        bpart = np.partition(b, 1, 1)[:, [1]]
        spart = np.partition(s, 1, 1)[:, [1]]
        z = np.concatenate((
            a[:, :, None], b[:, :, None], s[:, :, None],
            (a - b)[:, :, None], (a - amin)[:, :, None],
            (b - bmin)[:, :, None], (s - smin)[:, :, None],
            (a - apart)[:, :, None], (b - bpart)[:, :, None],
            (s - spart)[:, :, None]), 2)
        eye = np.broadcast_to(np.eye(k), (x.shape[0], k, k))
        return np.concatenate((z, eye), 2)

    F = features(X).reshape(-1, 30)
    mu = F.mean(0)
    sd = F.std(0) + 1e-6
    F = ((F - mu) / sd).reshape(n, k, 30)
    T = Y / Y.sum(1, keepdims=True)

    def train(seed):
        r = np.random.default_rng(seed)
        h1, h2 = 64, 32
        p = [r.normal(0, 30**-.5, (30, h1)), np.zeros(h1),
             r.normal(0, h1**-.5, (h1, h2)), np.zeros(h2),
             r.normal(0, h2**-.5, (h2, 1)), np.zeros(1)]
        m = [np.zeros_like(q) for q in p]
        v = [np.zeros_like(q) for q in p]
        step = 0
        for epoch in range(260):
            for i in r.permutation(n).reshape(-1, 256):
                if len(i) < 2:
                    continue
                z = F[i].reshape(-1, 30)
                t = T[i]
                z1 = z @ p[0] + p[1]
                a1 = np.maximum(z1, 0)
                z2 = a1 @ p[2] + p[3]
                a2 = np.maximum(z2, 0)
                q = (a2 @ p[4] + p[5]).reshape(len(i), k)
                q -= q.max(1, keepdims=True)
                pr = np.exp(q)
                pr /= pr.sum(1, keepdims=True)
                d = ((pr - t) / len(i)).reshape(-1, 1)
                g5 = a2.T @ d
                g6 = d.sum(0)
                d = (d @ p[4].T) * (z2 > 0)
                g3 = a1.T @ d
                g4 = d.sum(0)
                d = (d @ p[2].T) * (z1 > 0)
                gs = [z.T @ d, d.sum(0), g3, g4, g5, g6]
                step += 1
                for j in range(6):
                    m[j] = .9 * m[j] + .1 * gs[j]
                    v[j] = .999 * v[j] + .001 * gs[j]**2
                    p[j] -= .003 * (m[j] / (1 - .9**step)) / (np.sqrt(v[j] / (1 - .999**step)) + 1e-8)
        return p

    models = [train(s) for s in (12345, 23456, 34567)]

    def choose(x):
        z = ((features(np.asarray(x, dtype=np.float64)[None]).reshape(-1, 30) - mu) / sd)
        score = np.zeros(k)
        for p in models:
            a = np.maximum(z @ p[0] + p[1], 0)
            a = np.maximum(a @ p[2] + p[3], 0)
            score += (a @ p[4] + p[5]).ravel()
        return tuple(np.argsort(score, kind="stable")[-2:][::-1])

    return choose
